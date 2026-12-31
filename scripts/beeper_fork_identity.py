"""The copy's name and icon, and the settings for them that scripts/beeper-fork adds to the copy.

The choice is in the `identity` folder in the copy's data: settings.json and, for a chosen picture,
picture.png. Without one, the picture is beeper-fork-icon.png here. Every build and update reads
it. The window can only ask for the actions in `answer`, which check everything that they save.

macOS signs an app's name and icon together with its code, so changing them means signing the copy
again. That happens at a restart. Until then only the Dock shows the new icon.
"""
import base64
import contextlib
import fcntl
import hashlib
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

PURPLE = "#5c21bd"  # always behind the moon icon
BACKGROUNDS = {"white": "#ffffff", "black": "#2b2638", "gray": "#8e8e93", "purple": PURPLE, "blue": "#2563eb", "pink": "#f472b6"}
DEFAULT_PICTURE = Path(__file__).with_name("beeper-fork-icon.png")
DEFAULTS = {"name": "Beeper Nishly", "icon": {"background": "white", "face": True, "moon": True, "stars": True, "picture": True}}
DRAWING_TOOL = Path("Contents/Resources/beeper-fork-icon")
LSREGISTER = "/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister"


def check_name(name):
    """The name is also a file name, and Beeper splits its own path at `.app`."""
    if not isinstance(name, str):
        raise ValueError("The name isn't text.")
    name = " ".join(unicodedata.normalize("NFC", name).split())
    if not name:
        raise ValueError("Type a name.")
    if len(name) > 40:
        raise ValueError("Use a name with up to 40 characters.")
    if not name.isprintable() or re.search(r"[/:\\]|^\.|\.app", name, re.I):
        raise ValueError("A name can't have / : or \\, start with a dot, or include .app.")
    return name


def check_icon(icon):
    if not isinstance(icon, dict):
        raise ValueError("Those aren't icon settings.")
    icon = {**DEFAULTS["icon"], **icon}  # older settings have no background
    if icon["background"] not in list(BACKGROUNDS) or any(type(icon[key]) is not bool for key in ("face", "moon", "stars", "picture")):
        raise ValueError("Those aren't icon settings.")
    return {key: icon[key] for key in DEFAULTS["icon"]}


def run(*args):
    result = subprocess.run([str(arg) for arg in args], capture_output=True)
    if result.returncode:
        raise ValueError(result.stderr.decode(errors="replace").strip().split("\n")[-1] or f"{args[0]} failed.")
    return result.stdout


def info_of(app):
    return plistlib.loads((app / "Contents/Info.plist").read_bytes())


class Identity:
    def __init__(self, folder):
        self.folder = folder
        self.file = folder / "settings.json"
        self.chosen_picture = folder / "picture.png"
        self.name, self.icon = DEFAULTS["name"], dict(DEFAULTS["icon"])
        try:
            saved = json.loads(self.file.read_text())
            self.name, self.icon = check_name(saved["name"]), check_icon(saved["icon"])
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError) as error:
            print(f"Using the usual name and icon, because {self.file} can't be used: {error}", file=sys.stderr)

    @property
    def picture(self):
        return self.chosen_picture if self.chosen_picture.is_file() else DEFAULT_PICTURE

    def hides_background(self, tool):
        """Whether the picture covers the whole icon, as a photo does."""
        with contextlib.suppress(ValueError):  # a copy built before this can't tell
            return self.picture != DEFAULT_PICTURE and run(tool, "--covers", self.picture) == b"yes\n"
        return False

    @property
    def icon_id(self):
        picture = self.picture.read_bytes() if self.icon["picture"] else b""
        return hashlib.sha256(json.dumps(self.icon, sort_keys=True).encode() + picture).hexdigest()[:16]

    @property
    def id(self):
        return hashlib.sha256(f"{self.icon_id} {self.name}".encode()).hexdigest()[:12]

    def save(self):
        if not self.icon["picture"]:
            self.chosen_picture.unlink(missing_ok=True)
        if {"name": self.name, "icon": self.icon} == DEFAULTS:
            return self.file.unlink(missing_ok=True)
        new = self.folder / "settings.new"
        new.write_text(json.dumps({"name": self.name, "icon": self.icon}, indent=2, ensure_ascii=False) + "\n")
        os.replace(new, self.file)

    def draw(self, app, result, tool):
        """macOS doesn't let a tool run from inside an app that was changed and isn't signed yet."""
        color = BACKGROUNDS[self.icon["background"]] if self.icon["picture"] else PURPLE
        run(tool, app, json.dumps({**self.icon, "color": color}), self.picture, result)

    def dress(self, app, info, staging, tool):
        """Gives a copy that isn't signed yet its name and icon."""
        self.draw(app, staging / "icon.iconset", tool)
        run("iconutil", "-c", "icns", staging / "icon.iconset", "-o", app / "Contents/Resources" / info["CFBundleIconFile"])
        info.pop("CFBundleIconName", None)  # points to Beeper's icon, and would be used first
        info["CFBundleDisplayName"] = self.name
        # The menu bar shows CFBundleName. Electron finds its helper apps by it, but doesn't look at
        # translations, so only those change.
        for language in (app / "Contents/Resources").glob("*.lproj"):
            (language / "InfoPlist.strings").write_bytes(plistlib.dumps({"CFBundleName": self.name}))
        info.setdefault("LSEnvironment", {})["BEEPER_FORK_ICON"] = self.icon_id

    def is_applied(self, app):
        info = info_of(app)
        return (app.stem, info["CFBundleDisplayName"], info["LSEnvironment"].get("BEEPER_FORK_ICON")) == (self.name, self.name, self.icon_id)


def build_drawing_tool(staging):
    run("swiftc", "-O", Path(__file__).with_name("beeper-fork-icon.swift"), "-o", staging / DRAWING_TOOL.name)
    return staging / DRAWING_TOOL.name


def destination(app, name):
    """Where the copy goes with this name, unless another app is there."""
    path = app.with_name(f"{name}.app")
    if path.exists() and not path.samefile(app):  # the same with other capitals is fine
        raise ValueError(f"There's already another app named {name} in that folder.")
    return path


def running_copy(process, bundle_id):
    program = run("ps", "-o", "comm=", "-p", process).decode().strip()
    app = Path(program.split("/Contents/MacOS/")[0])
    if app.suffix != ".app" or info_of(app)["CFBundleIdentifier"] != bundle_id:
        raise ValueError("Only the copy can change its name and icon.")
    return app


def is_updating(bundle_id):
    return subprocess.run(["pgrep", "-f", re.escape(f"{bundle_id}.ShipIt")], capture_output=True).returncode == 0


def answer(action, process, wanted, folder, bundle_id, sign):
    """Answers the window. `wanted` comes from there, except for the picture, which the main process asks for."""
    folder.mkdir(parents=True, exist_ok=True)
    wanted = wanted if isinstance(wanted, dict) else {}
    with open(folder / "lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        app = running_copy(process, bundle_id)
        identity = Identity(folder)
        reply = {}
        if action == "save":
            try:
                if "icon" in wanted:
                    identity.icon = check_icon(wanted["icon"])
                if wanted.get("reset") is True:
                    identity.chosen_picture.unlink(missing_ok=True)
                if "name" in wanted:
                    name = check_name(wanted["name"])
                    destination(app, name)
                    identity.name = name
            except ValueError as error:
                reply["problem"] = str(error)
            identity.save()
        elif action == "picture":
            run(app / DRAWING_TOOL, "--picture", wanted["file"], folder / "picture.new")
            os.replace(folder / "picture.new", identity.chosen_picture)
            identity.icon["picture"] = True
            identity.save()
        elif action == "restart":
            prepare(app, identity, bundle_id, sign)
            log = open(folder.parent / "logs/identity.log", "w")
            subprocess.Popen([sys.argv[0], "--finish-identity", str(app)], start_new_session=True,
                             stdin=subprocess.DEVNULL, stdout=log, stderr=log)
            return {}
        elif action != "show":
            raise ValueError("The window asked for something unknown.")
        dock = folder / f"dock-{identity.icon_id}.png"
        if action != "show" or not dock.exists():
            identity.draw(app, folder / "drawing.png", app / DRAWING_TOOL)
            for old in folder.glob("dock-*.png"):
                old.unlink()
            os.replace(folder / "drawing.png", dock)
        if action != "show":
            reply["dock"] = str(dock)
        return {**reply, "name": identity.name, "icon": identity.icon, "defaults": DEFAULTS, "backgrounds": BACKGROUNDS,
                "hidesBackground": identity.hides_background(app / DRAWING_TOOL), "current": app.stem, "pending": not identity.is_applied(app),
                "preview": "data:image/png;base64," + base64.b64encode(dock.read_bytes()).decode()}


def prepared(app):
    return app.with_name(".beeper-fork-identity")


def prepare(app, identity, bundle_id, sign):
    """Makes and checks a copy with the new name and icon while this one is still running."""
    if is_updating(bundle_id):
        raise ValueError("An update is ready. Relaunch to install it, then restart from here.")
    destination(app, identity.name)
    staging = prepared(app)
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir()
    try:
        copy = staging / "unfinished.app"
        run("cp", "-cRp", app, copy)  # shares the files on disk, so it's quick
        clear_finder_icon(copy)
        info = info_of(copy)
        identity.dress(copy, info, staging, app / DRAWING_TOOL)
        (copy / "Contents/Info.plist").write_bytes(plistlib.dumps(info))
        requirement = run("codesign", "-d", "-r-", app).decode().split("designated => ")[1].strip()
        entitlements = staging / "entitlements.plist"
        entitlements.write_bytes(run("codesign", "-d", "--entitlements", "-", "--xml", app))
        sign(copy, entitlements)
        # With the same signature, macOS keeps the copy's permissions and sign-in.
        run("codesign", "--verify", "--deep", "--strict", "-R", f"={requirement}", copy)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def clear_finder_icon(app):
    """Removes an icon that Beeper's own App Icon setting added. The app can't be signed with it, and Beeper adds it again."""
    (app / "Icon\r").unlink(missing_ok=True)
    subprocess.run(["xattr", "-d", "com.apple.FinderInfo", str(app)], capture_output=True)


def finish(app, bundle_id):
    """Waits for the copy to quit, puts the prepared one in its place, and opens it."""
    staging, copy = prepared(app), prepared(app) / "unfinished.app"

    def wait_until(done, seconds):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if done():
                return True
            time.sleep(0.2)
        return False

    def has_quit():
        # Not its helpers, because some of them keep running after Beeper quits.
        return subprocess.run(["pgrep", "-f", re.escape(f"{app}/Contents/MacOS/")], capture_output=True).returncode != 0

    if not wait_until(has_quit, 120):
        shutil.rmtree(staging, ignore_errors=True)
        sys.exit("Beeper didn't quit, so nothing changed.")
    try:
        if not wait_until(lambda: not is_updating(bundle_id), 300) or info_of(app)["ElectronAsarIntegrity"] != info_of(copy)["ElectronAsarIntegrity"]:
            sys.exit("Beeper updated itself instead. Restart it again to change the name and icon.")
        new = destination(app, info_of(copy)["CFBundleDisplayName"])
        # Only the contents are swapped, so that an icon kept in the Dock still finds the renamed app.
        os.rename(app / "Contents", staging / "previous")
        try:
            os.rename(copy / "Contents", app / "Contents")
        except OSError:
            os.rename(staging / "previous", app / "Contents")
            raise
        clear_finder_icon(app)
        os.rename(app, new)
        app = new
        os.utime(app)  # tells Finder that the icon changed
        with contextlib.suppress(ValueError):
            run(LSREGISTER, "-f", app)
        print(f"The copy is now {app}")
    finally:
        shutil.rmtree(staging, ignore_errors=True)
        # `open` passes on its environment, which would hide the new settings in the app's own.
        subprocess.run(["open", str(app)], env={name: os.environ[name] for name in ("HOME", "USER", "LOGNAME", "PATH", "TMPDIR") if name in os.environ})


# The main process only passes on these four actions, and asks for the picture itself, so the window
# can't name a file or a program. `restart` prepares the new copy, and the window then quits as usual.
# When the app opens, the Dock shows an icon chosen since the app was built. An older one is left over.
IN_MAIN_PROCESS = """
forkIdentity:(()=>{
let {execFile}=process.getBuiltinModule(`child_process`),{readdirSync,statSync}=process.getBuiltinModule(`fs`),
{BEEPER_FORK_SCRIPT:script,BEEPER_FORK_ICON:builtIcon,BEEPER_USER_DATA_DIR:dataFolder}=process.env,
ask=(action,wanted)=>new Promise(resolve=>{
let child=execFile(script,[`--identity`,action,String(process.pid)],{maxBuffer:1e7},(error,stdout,stderr)=>{
let reply;
try{reply=JSON.parse(stdout)}catch{reply={problem:stderr.trim().split(`\\n`).pop()||`The fork's script didn't run.`}}
if(reply.dock)<app>.dock?.setIcon(reply.dock);
delete reply.dock;
resolve(reply)});
child.stdin?.on(`error`,()=>{});
child.stdin?.end(JSON.stringify(wanted??{}))});
try{
let chosen=readdirSync(`${dataFolder}/identity`).find(file=>/^dock-\\w+\\.png$/.test(file));
if(chosen&&chosen!==`dock-${builtIcon}.png`&&statSync(`${dataFolder}/identity/${chosen}`).mtimeMs>statSync(`${process.resourcesPath}/../Info.plist`).mtimeMs)
<app>.dock?.setIcon(`${dataFolder}/identity/${chosen}`)
}catch{}
return async(action,wanted)=>{
if(![`show`,`save`,`picture`,`restart`].includes(action))throw Error(`Unknown action`);
if(action!==`picture`)return ask(action,wanted);
let {canceled,filePaths}=await <dialog>.showOpenDialog(<windows>.activeAppWindow(),
{properties:[`openFile`],filters:[{name:`Pictures`,extensions:[`png`,`jpg`,`jpeg`,`heic`,`tif`,`tiff`,`webp`,`gif`,`bmp`,`icns`]}]});
return canceled||!filePaths[0]?ask(`show`):ask(action,{file:filePaths[0]})}
})(),
""".strip().replace("\n", "")

PANEL = """
forkIdentityPanel=()=>{
let {useState,useEffect,useRef}=<react>,{jsx,jsxs}=<jsx>,
[state,setState]=useState(null),[typedName,setTypedName]=useState(``),[restarting,setRestarting]=useState(!1),
queue=useRef({last:Promise.resolve(),wanted:null,icon:null,typed:null,timer:0}).current,
receive=(reply,isNew)=>{
if(isNew&&reply.icon){queue.icon=reply.icon;setTypedName(reply.name)}
setState(before=>({...before,problem:null,...reply,icon:queue.icon}));
if(reply.preview){globalThis.forkIconPreview=reply.preview;globalThis.dispatchEvent(new Event(`fork-icon`))}
return reply},
ask=(action,wanted,isNew)=>queue.last=queue.last.then(()=><api>.forkIdentity(action,wanted?.()))
.then(reply=>receive(reply,isNew),error=>receive({problem:error.message})),
save=wanted=>{
let isWaiting=queue.wanted;
queue.wanted={...isWaiting,...wanted};
if(!isWaiting)return ask(`save`,()=>{let latest=queue.wanted;queue.wanted=null;return latest})},
changeIcon=changes=>{
queue.icon={...queue.icon,...changes};
setState(before=>({...before,icon:queue.icon}));
save({icon:queue.icon})},
saveName=()=>{
clearTimeout(queue.timer);
let name=queue.typed;
queue.typed=null;
return name===null?null:save({name})},
typeName=name=>{
setTypedName(name);
clearTimeout(queue.timer);
queue.typed=name;
queue.timer=setTimeout(saveName,500)},
reset=()=>{
queue.typed=null;
queue.icon=state.defaults.icon;
setTypedName(state.defaults.name);
save({...state.defaults,reset:!0})},
restart=async()=>{
setRestarting(!0);
let reply=await saveName();
if(!reply?.problem)reply=await ask(`restart`);
setRestarting(!1);
if(!reply.problem)<api>.quitApp()};
useEffect(()=>{ask(`show`,null,!0);return saveName},[]);
if(!state)return null;
if(!state.icon)return jsx(`div`,{className:`description-text-no-padding`,children:state.problem});
let {icon,problem,pending,preview,current,backgrounds,hidesBackground}=state,isRenamed=typedName!==current,beeperIcon=<store>.localPrefsStore.prefs.app_icon_link,
row={display:`flex`,flexWrap:`wrap`,alignItems:`center`,gap:8},
button=(label,onClick,kind=`secondary`)=>jsx(`button`,{type:`button`,disabled:restarting,className:`btn-solid btn-solid-sm btn-solid-${kind}`,onClick,children:label},label),
detail=(key,label)=>jsxs(`label`,{style:{display:`flex`,alignItems:`center`,gap:6,padding:0,width:`auto`},children:[
jsx(`input`,{type:`checkbox`,checked:icon[key],onChange:event=>changeIcon({[key]:event.target.checked})}),label]},key),
swatch=([name,color])=>jsx(`button`,{type:`button`,role:`radio`,"aria-checked":icon.background===name,"aria-label":name,title:name[0].toUpperCase()+name.slice(1),disabled:restarting,
style:{width:26,height:26,padding:0,borderRadius:7,background:color,border:`1px solid rgba(128,128,128,.5)`,outline:icon.background===name?`2px solid var(--color-background-button-primary, #3b82f6)`:`none`,outlineOffset:2},
onClick:()=>changeIcon({background:name})},name);
return jsxs(`div`,{style:{display:`flex`,gap:20,padding:`12px 16px`,alignItems:`flex-start`},children:[
jsx(`img`,{src:preview,alt:`The icon`,draggable:!1,style:{width:112,height:112,flexShrink:0,margin:-8}},`preview`),
jsxs(`div`,{style:{display:`flex`,flexDirection:`column`,gap:12,flex:1,minWidth:0},children:[
jsx(`input`,{type:`text`,"aria-label":`App name`,value:typedName,maxLength:40,spellCheck:!1,style:{width:`100%`,maxWidth:260},onChange:event=>typeName(event.target.value)}),
icon.picture&&!hidesBackground&&jsxs(`div`,{role:`radiogroup`,"aria-label":`Icon background`,style:{...row,gap:10},children:[
jsx(`span`,{children:`Background`},`label`),...Object.entries(backgrounds).map(swatch)]}),
!icon.picture&&jsxs(`div`,{style:{...row,gap:16},children:[detail(`face`,`Face`),detail(`moon`,`Moon`),detail(`stars`,`Stars`)]}),
jsxs(`div`,{style:row,children:[
button(`Choose a picture...`,()=>ask(`picture`,null,!0)),
button(icon.picture?`Use the moon icon`:`Use the bubble icon`,()=>changeIcon({picture:!icon.picture})),
button(`Reset`,reset)]}),
problem&&jsx(`div`,{role:`alert`,style:{color:`var(--color-background-button-danger)`},children:problem}),
pending&&jsxs(`div`,{style:row,children:[
jsx(`span`,{className:`description-text-no-padding`,style:{flex:`1 1 180px`},children:isRenamed?`This app is still called ${current} until you restart it here. Quitting doesn't rename it.`:`The Dock already shows the new icon. Restart to change it everywhere.`}),
button(restarting?`Getting ready...`:isRenamed?`Restart to rename`:`Restart to change the icon`,restart,`primary`)]}),
beeperIcon!==void 0&&beeperIcon!==`Beeper Squared`&&jsx(`span`,{className:`description-text-no-padding`,
children:`You chose an icon in Beeper's own App Icon setting. It replaces this one whenever Beeper starts.`})]})]})},
""".strip().replace("\n", "")


def name_and_icon(change):
    return [
        change(1, r"(?P<before>\{let\{window:NAME\}=(?P<windows>NAME),NAME=NAME=>(?P<dialog>NAME)\.showOpenDialog\((?P=windows)\.activeAppWindow\(\)"
                  r".{0,2500}?setDockMenu\(NAME\)\{(?P<app>NAME)\.dock\?\.setMenu\(.{0,500}?)(?P<icon>setAppIcon:(?P<setter>NAME)\.setAppIcon\.bind\((?P=setter)\),)",
               "<before>" + IN_MAIN_PROCESS + "<icon>"),
        # Next to Beeper's own App Icon setting, which stays as it is, along with who can use it.
        change(1, r"(?P<names>var NAME,NAME,NAME,NAME,NAME)(?P<start>;function NAME\(\)\{return\(NAME=NAME\(\(\(\)=>\{.{0,300}?"
                  r"(?P<jsx>NAME)=NAME\(\),NAME=NAME=>logger\.log\(`\[AppIconPrefs\]::changeIcon \$\{NAME\}`\),)"
                  r"(?=NAME=\(\)=>\{let NAME=\(0,(?P<react>NAME)\.useContext\).{0,400}?(?P<store>NAME)\.removeToast\(.{0,400}?(?P<api>NAME)\.resetAppIcon\(\))",
               "<names>,forkIdentityPanel<start>" + PANEL),
        change(1, r"(?P<before>\]\},)(?P<icon>\{title:NAME\(`App Icon`\),canShow:)",
               "<before>{title:`Name and Icon`,items:[{type:`custom`,displayName:`App name and icon`,"
               "searchKeywords:[`rename`,`dock`,`logo`,`picture`],component:forkIdentityPanel}]},<icon>"),
        # The first of Beeper's icons is whatever the app came with, so show that instead of Beeper's own.
        change(1, r"(?P<start>\(\{icon:(?P<choice>NAME),changeIcon:NAME\}\)=>\{let NAME=NAME\.localPrefsStore\.prefs\[NAME\.APP_ICON_LINK\]\?\?(?P<first>NAME)\.link,"
                  r"(?P<picture>NAME)=\(0,(?P<react>NAME)\.useMemo\)\(.{0,500}?,\[(?P=choice)\.link,(?P=choice)\.source\]\))(?P<rest>;return.{0,400}?,src:)(?P=picture)\}",
               "<start>,[ownPicture,setOwnPicture]=(0,<react>.useState)(globalThis.forkIconPreview);"
               "(0,<react>.useEffect)(()=>{let update=()=>setOwnPicture(globalThis.forkIconPreview);"
               "update();globalThis.addEventListener(`fork-icon`,update);return()=>globalThis.removeEventListener(`fork-icon`,update)},[])"
               "<rest><choice>===<first>&&ownPicture||<picture>}"),
    ]
