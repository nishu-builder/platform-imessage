// Opens a separate copy of the app on made-up chats, and drives its windows.
//
// The copy has its own data folder. macOS's sandbox keeps it off the internet and away from
// Messages, the clipboard, other Beeper data and the Applications folders.
import { execFileSync, spawn, spawnSync } from 'node:child_process'
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { homedir, tmpdir } from 'node:os'
import path from 'node:path'
import { DatabaseSync } from 'node:sqlite'
import { setTimeout as wait } from 'node:timers/promises'

const SCRIPTS = path.join(import.meta.dirname, '..')
const HOME = homedir()

export async function until(check, what, seconds = 20) {
  for (const end = Date.now() + seconds * 1000; Date.now() < end; await wait(100)) {
    const result = await check()
    if (result) return result
  }
  throw new Error(`Timed out waiting for ${what}.`)
}

const sandbox = folder => `(version 1)
(allow default)
(deny network*)
(allow network* (local unix-socket) (remote unix-socket))
(allow network-bind network-inbound (local ip "localhost:*"))
(allow network-outbound (remote ip "localhost:*"))
(deny appleevent-send)
(deny mach-lookup (global-name "com.apple.pasteboard.1"))
(deny file-read* file-write* ${['Messages', 'Application Support/AddressBook', 'Caches/BeeperForkTest'].map(name => `(subpath "${HOME}/Library/${name}")`).join(' ')}
  (regex #"^${HOME}/Library/Application Support/Beeper"))
(deny file-write* (subpath "${HOME}") (subpath "/Applications"))
(allow file-write* (subpath "${folder}") (subpath "${HOME}/Library/Caches") (subpath "${HOME}/Library/Preferences") (subpath "${HOME}/Library/Saved Application State"))
`

// Answers the name and icon settings, as scripts/beeper-fork does for the installed copy. It only shows them.
const identity = (app, data) => `#!/usr/bin/env python3
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, ${JSON.stringify(SCRIPTS)})
import beeper_fork_identity as settings
settings.running_copy = lambda *_: Path(${JSON.stringify(app)})
if sys.argv[1:3] == ["--identity", "show"]:
    print(json.dumps(settings.answer("show", "", json.load(sys.stdin), Path(${JSON.stringify(path.join(data, 'identity'))}), "", None)))
`

class Page {
  static async open(target) {
    const page = new Page()
    page.waiting = new Map()
    page.last = 0
    page.socket = new WebSocket(target.webSocketDebuggerUrl)
    page.socket.onmessage = ({ data }) => {
      const reply = JSON.parse(data)
      page.waiting.get(reply.id)?.(reply)
      page.waiting.delete(reply.id)
    }
    await new Promise((resolve, reject) => Object.assign(page.socket, { onopen: resolve, onerror: reject }))
    return page
  }

  async send(method, params = {}) {
    const id = ++this.last
    const reply = await new Promise(resolve => {
      this.waiting.set(id, resolve)
      this.socket.send(JSON.stringify({ id, method, params }))
    })
    if (reply.error) throw new Error(`${method}: ${reply.error.message}`)
    return reply.result
  }

  /** Runs a function in the page. */
  async run(job, ...args) {
    const { result, exceptionDetails: problem } = await this.send('Runtime.evaluate', {
      expression: `(document => (${job})(...${JSON.stringify(args)}))(${this.document ?? 'document'})`, awaitPromise: true, returnByValue: true,
    })
    if (problem) throw new Error(problem.exception?.description ?? problem.text)
    return result.value
  }

  size(width, height) {
    return this.send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1.7, mobile: false })
  }

  /** Where a text is on the page. */
  find(text, minX = 0) {
    return until(() => this.run((wanted, left) => {
      const texts = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
      while (texts.nextNode()) {
        if (texts.currentNode.data.trim() !== wanted) continue
        const range = document.createRange()
        range.selectNodeContents(texts.currentNode)
        const { x, y, width, height } = range.getBoundingClientRect()
        if (width && x >= left) return { x, y, width, height }
      }
    }, text, minX), `“${text}”`)
  }

  mouse(type, x, y, more) {
    return this.send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1, buttons: type === 'mouseReleased' ? 0 : 1, ...more })
  }

  async click(x, y) {
    await this.mouse('mousePressed', x, y)
    await this.mouse('mouseReleased', x, y)
  }

  async drag(from, to) {
    await this.mouse('mousePressed', from.x, from.y)
    for (let step = 1; step <= 12; step++) {
      await this.mouse('mouseMoved', from.x + ((to.x - from.x) * step) / 12, from.y + ((to.y - from.y) * step) / 12)
      await wait(25)
    }
    await this.mouse('mouseReleased', to.x, to.y)
  }

  async press(key, number, modifiers = 0) {
    const code = { ',': 'Comma', Escape: 'Escape' }[key] ?? `Key${key.toUpperCase()}`
    const press = { key, code, windowsVirtualKeyCode: number, modifiers }
    await this.send('Input.dispatchKeyEvent', { type: 'rawKeyDown', ...press })
    await this.send('Input.dispatchKeyEvent', { type: 'keyUp', ...press })
    await wait(300)
  }

  command(key) {
    return this.press(key, key === ',' ? 188 : key.toUpperCase().charCodeAt(0), 4)
  }

  type(text) {
    return this.send('Input.insertText', { text })
  }

  async picture() {
    await wait(700) // for animations to end
    const { data } = await this.send('Page.captureScreenshot', { format: 'webp', quality: 88 })
    return `data:image/webp;base64,${data}`
  }
}

export class SampleApp {
  constructor(installed) {
    this.folder = mkdtempSync(path.join(execFileSync('realpath', [tmpdir()], { encoding: 'utf8' }).trim(), 'readme-pictures-'))
    this.app = path.join(this.folder, 'Beeper Nishly.app')
    this.data = path.join(this.folder, 'data')
    mkdirSync(this.data)
    execFileSync('cp', ['-Rc', installed, this.app])
    writeFileSync(path.join(this.folder, 'sandbox'), sandbox(this.folder))
    writeFileSync(path.join(this.folder, 'identity'), identity(this.app, this.data))
    chmodSync(path.join(this.folder, 'identity'), 0o755)
    writeFileSync(path.join(this.data, 'config.json'), JSON.stringify({ no_enforce_app_location: true, launch_app_minimized: true }))
    this.checkSandbox()
  }

  /** Tries what the copy mustn't be able to do. */
  checkSandbox() {
    const works = (...command) => spawnSync('sandbox-exec', ['-f', path.join(this.folder, 'sandbox'), ...command], { stdio: 'ignore' }).status === 0
    const problem = !works('/usr/bin/true') ? 'does not start'
      : works('/usr/bin/nc', '-z', '-G', '3', '1.1.1.1', '443') ? 'can go online'
      : works('/bin/ls', `${HOME}/Library/Messages`) ? 'can read Messages'
      : works('/bin/test', '-w', '/Applications') ? 'can change the Applications folder' : undefined
    if (!problem) return
    rmSync(this.folder, { recursive: true, force: true })
    throw new Error(`The sample app's sandbox ${problem}.`)
  }

  launch() {
    rmSync(path.join(this.data, 'DevToolsActivePort'), { force: true })
    this.process = spawn('sandbox-exec', ['-f', path.join(this.folder, 'sandbox'), path.join(this.app, 'Contents/MacOS/Beeper Nightly'),
      '--no-sandbox', '--use-mock-keychain', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows', '--remote-debugging-port=0', '--lang=en-US'], {
      cwd: this.folder, stdio: 'ignore',
      env: {
        HOME, USER: process.env.USER, TMPDIR: `${this.folder}/`, PATH: '/usr/bin:/bin', LANG: 'en_US.UTF-8',
        BEEPER_USER_DATA_DIR: this.data, BEEPER_AGENT_HARNESS: 'true', BEEPER_FORK_SCRIPT: path.join(this.folder, 'identity'),
      },
    })
    this.exited = new Promise(resolve => this.process.once('exit', resolve))
  }

  /** Opens the app on these chats and gives its main window. */
  async open(sync, rows) {
    const database = path.join(this.data, 'index.db')
    writeFileSync(path.join(this.data, 'agent-sync.json'), JSON.stringify(sync))
    if (!existsSync(database)) {
      // The app makes its own empty database. It writes the version once that's done.
      this.launch()
      await until(() => existsSync(path.join(this.data, 'migration-version')), 'the app to make its database')
      await this.close()
    }
    const db = new DatabaseSync(database)
    for (const table of ['threads', 'mx_room_messages', 'mx_read_receipts', 'accounts', 'key_values']) db.exec(`DELETE FROM ${table}`)
    for (const [key, value] of Object.entries(rows)) db.prepare('INSERT INTO key_values (key, value) VALUES (?, ?)').run(key, JSON.stringify(value))
    db.close()
    this.launch()
    this.main = await this.window(target => target.url.startsWith('file:'), 'the main window')
    return this.main
  }

  /**
   * Opens the settings inside the hidden main window. Beeper draws them in any window it's given,
   * and a real one would come to the front and take what you're typing somewhere else.
   */
  async settings() {
    await this.main.run(() => {
      window.open = () => {
        const frame = Object.assign(document.createElement('iframe'), { id: 'settings' })
        frame.style = 'position:fixed;inset:0;width:100%;height:100%;border:0;z-index:99999'
        document.body.append(frame)
        return frame.contentWindow
      }
    })
    await this.main.command(',')
    const page = Object.create(this.main)
    page.document = 'window.document.getElementById("settings").contentDocument'
    page.show = shown => this.main.run(shown => {
      document.getElementById('settings').style.visibility = shown ? 'visible' : 'hidden'
      for (const element of document.body.children) if (element.id !== 'settings') element.style.opacity = shown ? 0 : ''
    }, shown)
    return page
  }

  async window(matches, what) {
    const portFile = path.join(this.data, 'DevToolsActivePort')
    const target = await until(async () => {
      if (!existsSync(portFile)) return
      const port = readFileSync(portFile, 'utf8').split('\n')[0]
      const targets = await fetch(`http://localhost:${port}/json`).then(reply => reply.json()).catch(() => [])
      return targets.find(item => item.type === 'page' && matches(item))
    }, what)
    return Page.open(target)
  }

  async close() {
    if (!this.process) return
    this.process.kill('SIGKILL') // nothing in it is worth saving, and it's slow to quit
    await this.exited
    this.process = undefined
  }

  async remove() {
    await this.close()
    rmSync(this.folder, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 })
  }
}
