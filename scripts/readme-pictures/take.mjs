#!/usr/bin/env node
// Takes the pictures in .github/README.md, in the real app with made-up chats:
//
//     node scripts/readme-pictures/take.mjs [path to Beeper Nishly.app]
//
// It works on a hidden, separate copy that never signs in or goes online, so your own app can stay open.
// Look at the result before committing it. With --separate, it also saves each picture in the
// folder that it names.
import { execFileSync } from 'node:child_process'
import { mkdirSync, readdirSync, writeFileSync } from 'node:fs'
import { homedir } from 'node:os'
import path from 'node:path'
import { setTimeout as wait } from 'node:timers/promises'
import { SampleApp, until } from './app.mjs'
import { carousel } from './carousel.mjs'
import { signedIn, sync } from './chats.mjs'

const WINDOW = { width: 1040, height: 645 }
const CHAT_LEFT = 320 // the chat list ends here
const RESULTS = path.join(import.meta.dirname, '../../.github')

const COLORS = [
  { light: { accent: '#d9468f', sidebar: '#ffe9f3', theirs: '#ffe3ef' }, dark: { accent: '#e0559b', sidebar: '#33202b', theirs: '#4a2c3b' } },
  { light: { accent: '#2f8f63', sidebar: '#e4f5ec', theirs: '#dcf1e6' }, dark: { accent: '#35a06f', sidebar: '#1b2e26', theirs: '#28453a' } },
]

function installedApp() {
  const folder = path.join(homedir(), 'Applications')
  return readdirSync(folder).filter(name => name.endsWith('.app')).map(name => path.join(folder, name)).find(app => {
    try {
      return execFileSync('defaults', ['read', `${app}/Contents/Info`, 'CFBundleIdentifier'], { encoding: 'utf8', stdio: 'pipe' }).trim() === 'com.nishu-builder.beeper-fork-test'
    } catch {
      return false
    }
  })
}

/** Runs in the page: draws three photos and pastes them into the message box. */
async function pastePhotos() {
  const looks = [['#7cc4ff', '#4d8a6a', '#2f6650', 0.72], ['#ffb87a', '#a8577e', '#6d3a68', 0.3], ['#b9a2ff', '#5b6bc0', '#38488f', 0.62]]
  const files = await Promise.all(looks.map(async ([sky, far, near, sun], index) => {
    const canvas = Object.assign(document.createElement('canvas'), { width: 900, height: 900 })
    const draw = canvas.getContext('2d')
    const shape = (color, points) => {
      draw.fillStyle = color
      draw.beginPath()
      points.forEach(([x, y]) => draw.lineTo(x * 900, y * 900))
      draw.fill()
    }
    shape(sky, [[0, 0], [1, 0], [1, 1], [0, 1]])
    draw.fillStyle = '#fffd'
    draw.beginPath()
    draw.arc(sun * 900, 250, 85, 0, 7)
    draw.fill()
    shape(far, [[0, 0.73], [0.29, 0.43], [0.48, 0.62], [0.66, 0.5], [1, 0.79], [1, 1], [0, 1]])
    shape(near, [[0, 0.86], [0.34, 0.71], [0.62, 0.82], [1, 0.68], [1, 1], [0, 1]])
    const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.92))
    return new File([blob], `hike-${index + 1}.jpg`, { type: 'image/jpeg' })
  }))
  const box = [...document.querySelectorAll('[contenteditable=true],textarea')].at(-1)
  box.focus()
  const clipboardData = new DataTransfer()
  files.forEach(file => clipboardData.items.add(file))
  box.dispatchEvent(new ClipboardEvent('paste', { clipboardData, bubbles: true, cancelable: true }))
}

async function openChats(app, theme, unreadFrom) {
  const page = await app.open(sync(unreadFrom), signedIn(theme))
  await page.send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: theme }] })
  await page.send('Emulation.setScrollbarsHidden', { hidden: true })
  await page.size(WINDOW.width, WINDOW.height)
  await page.find('Bring Sam!', CHAT_LEFT)
  await wait(1500)
  return page
}

/** A picture of the chat. Only the text from here may be in the message box, never something typed elsewhere. */
async function pictureOfChat(page, message = '') {
  const picture = await page.picture()
  const typed = await page.run(() => [...document.querySelectorAll('[contenteditable=true]')].at(-1).innerText.trim())
  if (typed !== message) throw new Error('The message box has other text in it. Leave the sample app alone and try again.')
  return picture
}

async function takeAll(app, theme) {
  let page = await openChats(app, theme, 'Dinner at 7?')
  const clicked = await page.find('Dinner at 7?', CHAT_LEFT)
  const unread = await pictureOfChat(page)
  await app.close()

  page = await openChats(app, theme)
  const plain = await pictureOfChat(page)
  const [from, to] = [await page.find('Dinner at 7?', CHAT_LEFT), await page.find('I’ll book a table', CHAT_LEFT)]
  const end = { x: to.x + to.width + 90, y: to.y + 12 }
  await page.drag({ x: from.x + 4, y: from.y + 8 }, end)
  const selected = await pictureOfChat(page)
  await page.press('Escape', 27)

  await page.command('k')
  await wait(600)
  await page.type('me')
  await wait(900)
  const search = await page.picture()
  await page.press('Escape', 27)
  const chat = await page.find('Maya Torres') // Escape can close the chat too
  await page.click(chat.x + 5, chat.y + 5)
  await page.find('Bring Sam!', CHAT_LEFT)

  const settings = await app.settings()
  const goTo = async (name, section) => {
    const { x, y } = await settings.find(name)
    await settings.click(x + 5, y + 5)
    await settings.find(section)
  }
  await settings.show(true)
  await goTo('Appearance', 'Your Colors')
  await until(() => settings.run(() => document.body.innerText.includes('No Beeper plan needed')), 'the icons')
  const showSection = title => settings.run(wanted => {
    const titles = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
    while (titles.nextNode()) if (titles.currentNode.data.trim() === wanted) return titles.currentNode.parentElement.scrollIntoView({ block: 'start' })
  }, title)
  await showSection('App Name')
  const icons = await settings.picture()

  const colors = [plain]
  for (const choice of COLORS) {
    await page.run(wanted => forkTheme.replace(wanted), choice)
    await settings.show(false)
    colors.push(await pictureOfChat(page))
  }
  await settings.show(true)
  await goTo('Hotkeys', 'Hotkeys') // the color editor reads the new colors when it's opened again
  await goTo('Appearance', 'Your Colors')
  await showSection('Your Colors')
  colors.push(await settings.picture())
  await page.run(() => forkTheme.replace({}))
  await settings.show(false)

  await page.run(pastePhotos)
  await wait(1200)
  await page.type('Made it to the top!')
  const photos = await pictureOfChat(page, 'Made it to the top!')
  await app.close()

  return [
    { title: 'Text and photos arrive as one message', text: 'Hit send once. They no longer go out separately.', pictures: [photos] },
    { title: 'Mark a chat unread from any message', text: '⌥-click a message, or a chat in the left bar.', pictures: [unread],
      pointer: { x: clicked.x + clicked.width - 14, y: clicked.y + 10, key: '⌥' } },
    { title: 'Drag across messages to copy them all', text: 'Press ⌘C, and the copied text says who wrote what.', pictures: [selected], pointer: end },
    { title: 'Search “me” to find your own chat', text: 'It comes up first in ⌘K, not every group you’re in.', pictures: [search] },
    { title: 'Choose your own colors', text: 'The whole app changes while you pick them.', pictures: colors },
    { title: 'Free app icons, and any name you like', text: 'Rename the app, pick a background, or add your own picture.', pictures: [icons] },
  ]
}

const [flag, folder] = process.argv.includes('--separate') ? process.argv.splice(process.argv.indexOf('--separate'), 2) : []
const installed = process.argv[2] ?? installedApp()
if (!installed) throw new Error('Set up Beeper Nishly first, or say where it is.')

const results = await Promise.allSettled(['light', 'dark'].map(async theme => {
  const app = new SampleApp(installed)
  try {
    const slides = await takeAll(app, theme)
    writeFileSync(path.join(RESULTS, `features-${theme}.svg`), carousel(slides, theme, WINDOW))
    if (flag) {
      mkdirSync(folder, { recursive: true })
      slides.forEach(({ pictures }, slide) => pictures.forEach((picture, place) =>
        writeFileSync(path.join(folder, `${theme}-${slide + 1}${'abcd'[place]}.webp`), Buffer.from(picture.split(',')[1], 'base64'))))
    }
  } finally {
    await app.remove()
  }
}))
for (const { reason } of results) if (reason) throw reason
