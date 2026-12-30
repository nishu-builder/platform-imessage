"""An editor for Beeper's colors, which beeper_fork_interface.py adds to Settings > Appearance.

Beeper has a few color presets and a file for custom CSS, both free. This is separate from them: it
keeps its colors in this Mac's local storage, and writes them to its own style sheet. Without any
colors there is no style sheet, and Beeper looks as it always does.
"""

# Works out a full set of Beeper's color variables from the few colors that were picked, and keeps
# text readable on them. Beeper copies style sheets from its main window to the others, but too late
# to follow a color while it's being dragged, so this updates every window itself.
THEME = r"""
globalThis.forkTheme=(()=>{
let modes=[`light`,`dark`],
parts={accent:`Accent`,background:`Background`,sidebar:`Sidebar`,mine:`My bubbles`,theirs:`Their bubbles`,text:`Text`},
defaults={light:{accent:`#0d4ffb`,background:`#ffffff`,sidebar:`#eaebf0`,text:`#202124`},
dark:{accent:`#2561fb`,background:`#000000`,sidebar:`#1c1d1e`,text:`#f6f6f6`}},
channels=color=>[1,3,5].map(start=>parseInt(color.slice(start,start+2),16)),
pair=value=>Math.round(value).toString(16).padStart(2,`0`),
mixed=(color,other,share)=>`#`+channels(color).map((value,place)=>pair(value+(channels(other)[place]-value)*share/100)).join(``),
faded=(color,share)=>color+pair(share*2.55),
brightness=color=>{
let [red,green,blue]=channels(color).map(value=>value/255).map(value=>value<=.04045?value/12.92:((value+.055)/1.055)**2.4);
return .2126*red+.7152*green+.0722*blue},
contrast=(color,other)=>{
let [darker,lighter]=[brightness(color),brightness(other)].sort((first,second)=>first-second);
return (lighter+.05)/(darker+.05)},
isDark=color=>contrast(color,`#ffffff`)>contrast(color,`#000000`),
readable=(color,behind,least)=>{
let target=isDark(behind)?`#ffffff`:`#000000`;
for(let share=0;share<100;share+=4){
let attempt=mixed(color,target,share);
if(contrast(attempt,behind)>=least)return attempt}
return target},
onTop=color=>contrast(color,`#ffffff`)>=3.5?`#ffffff`:`#171717`,

resolve=(mode,colors=state.colors[mode])=>{
let plain=defaults[mode],background=colors.background??plain.background,
textOn=color=>readable(colors.text??defaults[isDark(color)?`dark`:`light`].text,color,7),
text=textOn(background),accent=readable(colors.accent??plain.accent,background,3);
return{background,text,accent,textOn,
sidebar:colors.sidebar??(colors.background?mixed(background,text,6):plain.sidebar),
mine:colors.mine??accent,
theirs:colors.theirs??mixed(background,text,isDark(background)?14:7)}},

accents=(accent,background)=>({
"color-primary":accent,"color-brand":accent,"gradient-brand":`linear-gradient(${accent},${accent})`,
"color-outline-variant":mixed(background,accent,50),
"color-base-system-blue-80":mixed(accent,background,30),"color-base-system-blue-90":accent,
"color-base-system-blue-100":mixed(accent,`#000000`,8),"color-base-system-blue-110":accent,
"theme-accent":accent,"theme-accent-fill":faded(accent,14),"toggle-accent":accent,"app-focus-ring":accent,"checkbox-style-bg-selected":accent,
"appearance-color-bg-fill-main":accent,"appearance-color-bg-fill-main-pressed":accent,"appearance-color-bg-fill-main-disabled":faded(accent,50),
"appearance-color-bg-fill-main-muted":faded(accent,14),"appearance-color-bg-fill-main-muted-pressed":faded(accent,26),
"appearance-color-border-main":faded(accent,40),"appearance-color-border-main-emphasis":accent,
"appearance-color-text-main":accent,"appearance-color-text-main-disabled":faded(accent,50),"appearance-color-text-on-main":onTop(accent)}),

surfaces=(background,text,raised)=>{
let dark=isDark(background),step=share=>mixed(background,text,share),
second=readable(step(68),background,4.5),third=step(45),
grays=dark?[4,7,10,13,15,18,22,29,35,42,52,70,97]:[1,3,5,8,10,12,15,24,30,42,52,69,99],
sheer=share=>faded(text,share),
tokens={
"color-on-surface":text,"color-fg":text,"color-text-primary":text,"color-text-button-secondary":text,
"color-on-surface-rgb":`from ${text} r g b`,"color-fg-rgb":`from ${text} r g b`,"color-surface-dark":text,"color-surface-dark-rgb":`from ${text} r g b`,
"color-on-surface-variant":second,"color-on-surface-variant-rgb":`from ${second} r g b`,"color-text-secondary":second,"color-text-tertiary":third,
"color-container-content-base-1":second,"color-on-secondary-container":second,"color-on-tertiary-container":second,
"color-text-neutrals":text,"color-text-neutrals-weak":second,"color-text-neutrals-subtle":third,
"color-icon-neutrals":second,"color-icon-neutrals-strong":text,"color-icon-neutrals-weak":third,
"color-text-translucent":text,"color-text-translucent-weak":second,"color-text-translucent-subtle":third,
"color-icon-translucent":second,"color-icon-translucent-strong":text,"color-icon-translucent-weak":third,
"color-bg":background,"color-surface":background,"color-surface-dim":step(dark?0:8),
"color-background-elevated":raised??(dark?step(10):background),"color-background-elevated-hover":step(dark?15:8),
"color-background-grouped":dark?step(7):background,"color-background-grouped-weak":step(dark?4:5),
"color-primary-container":dark?step(8):background,"color-tertiary-container":step(dark?8:4),
"color-container-inside-secondary-container":step(dark?18:14),
"color-background-emoji-mart":dark?step(10):background,"color-background-menu-opaque":step(dark?10:8),"color-background-input":step(dark?4:3),
"color-background-select":dark?step(29):background,"color-background-button-secondary":dark?step(29):background,
"color-background-button-secondary-active":step(dark?42:3),"color-border-button-secondary":step(dark?35:12),
"color-background-button-secondary-disabled":dark?step(22):background,"color-background-select-disabled":dark?step(22):background,
"color-border-button-secondary-disabled":step(dark?22:8),"color-text-button-secondary-disabled":third,
"color-outline":step(dark?30:34),"color-backing-shade":sheer(10),"color-bg-fill-primary":sheer(dark?10:6),
"color-background-selected":sheer(10),"color-background-kbd":sheer(15),"color-background-tag":sheer(10),"color-background-menu-badge":sheer(10),
"color-background-button-translucent":sheer(10),"color-background-button-translucent-active":sheer(15),
"color-background-button-ghost-hover":sheer(10),"color-background-button-ghost-active":sheer(15),
"color-background-scrollbar":sheer(30),"color-background-scrollbar-hover":sheer(50),
"color-border-neutrals":step(dark?18:12),"color-border-neutrals-weak":step(dark?13:8),
"color-border-translucent":sheer(10),"color-border-translucent-weak":sheer(5),"color-border-translucent-strong":sheer(15),
"color-scrim":faded(background,58),"color-glass-surface":faded(background,38),"color-glass-container":faded(background,19)};
[10,20,30,40,50,60,70,80,85,90,100,110,120].forEach((gray,place)=>{tokens[`color-base-gray-${gray}`]=step(grays[place])});
for(let share of [0,1,2,3,5,6,8,10,15,20,30,40,50,60,70,80,90,95]){
tokens[`appearance-alpha-${share}`]=sheer(share);
tokens[`appearance-alpha-inverse-${share}`]=faded(background,share)}
for(let [name,value] of Object.entries({
"text-primary":text,"text-secondary":second,"text-tertiary":third,"text-quaternary":step(22),"text-inverse":background,
"bg-primary":raised??background,"bg-primary-elevated":raised??(dark?step(8):background),"bg-secondary":step(8),"bg-secondary-elevated":dark?step(12):background,"bg-inverse":text,
"bg-fill-primary":sheer(dark?10:6),"bg-fill-secondary":sheer(dark?15:10),"bg-fill-tertiary":sheer(dark?20:15),"bg-fill-quaternary":sheer(40),
"bg-fill-pressed":sheer(dark?10:8),"bg-fill-disabled":sheer(dark?8:3),
"bg-fill-primary-inverse":faded(background,10),"bg-fill-secondary-inverse":faded(background,15),
border:sheer(15),"border-secondary":sheer(10),"border-tertiary":sheer(14),"border-emphasis":step(80)}))
tokens[`appearance-color-${name}`]=tokens[`semantic-colors-${name}`]=value;
return tokens},

rule=(selector,tokens,text)=>`${selector}{${Object.entries(tokens).map(([name,value])=>`--${name}:${value};`).join(``)}${text?`color:${text}`:``}}`,
sheetFor=mode=>{
let colors=state.colors[mode],shown=resolve(mode),{background,text,accent,sidebar,mine,theirs,textOn}=shown,
surface=colors.background||colors.text,page={},rules=[];
if(!Object.keys(colors).length)return``;
if(colors.accent||colors.background)Object.assign(page,accents(accent,background));
if(surface)Object.assign(page,surfaces(background,text),{"color-secondary-container":theirs});
if(colors.mine)Object.assign(page,{"bubble-out-bg":mine,"bubble-out-fg":onTop(mine),"bubble-out-quote-fg":readable(mine,background,3)});
if(colors.sidebar||colors.background){
page[`left-pane-bg`]=`transparent`;
rules.push(`:root body:where(:not(:has(>#popover-window-root))){background:${sidebar}}`)}
rules.push(rule(`:root:root:root:where(:not(:has(>body>#popover-window-root))),:root:root body:where(:not(:has(>#popover-window-root)))`,page));
if(colors.accent)rules.push(rule(`:root:root:root:where(:has(>body>#popover-window-root)),:root:root body:where(:has(>#popover-window-root))`,
accents(readable(colors.accent,defaults[mode].background,3),defaults[mode].background)));
if(colors.accent||colors.mine)rules.push(`.bubble-mode .is-sender .read-more-button:not(.error){color:var(--bubble-out-fg)}`);
if(surface||colors.sidebar)rules.push(rule(`.threads-list-container,.prefs-left-pane-container,.locked-app,.ThreadInfoBrowserWindow-module__container`,
surfaces(sidebar,textOn(sidebar),mixed(sidebar,textOn(sidebar),10)),textOn(sidebar)));
if(colors.accent||surface||colors.theirs)rules.push(rule(`.conversation`,{"color-highlight-reaction":mixed(theirs,accent,25)}));
if(surface||colors.theirs)rules.push(rule(`.conversation`,{"color-secondary-container":theirs,"color-background-message-bubble-received":theirs}),
rule([`.MessageContent-module__contents:not(.MessageContent-module__isSender)`,`.LinkPreview-module__container`,`.AttachmentFileRow-module__row`,
`.FileAttachment-module__container`,`.BrandTypingIndicator-module__bubble`,`.message-reaction-container`,`.contact-attachment`,`.audio-player`]
.map(name=>`:where(.conversation) ${name}`).join(),surfaces(theirs,textOn(theirs)),textOn(theirs)));
return`@media (prefers-color-scheme:${mode}){${rules.join(``)}}`},

cleaned=theme=>Object.fromEntries(modes.map(mode=>[mode,Object.fromEntries(Object.keys(parts)
.filter(part=>/^#[\da-f]{6}$/i.test(theme?.[mode]?.[part])).map(part=>[part,theme[mode][part].toLowerCase()]))])),
isEmpty=theme=>modes.every(mode=>!Object.keys(theme[mode]).length),
load=()=>{
let stored;
try{stored=JSON.parse(localStorage.getItem(`fork-theme`))}catch(error){logger.error(`fork: couldn't read the saved colors`,error)}
return{colors:cleaned(stored?.colors),
saved:(Array.isArray(stored?.saved)?stored.saved:[]).filter(theme=>theme?.name).map(theme=>({name:String(theme.name).slice(0,40),...cleaned(theme)}))}},
state=load(),before=null,

show=()=>{
let sheet=modes.map(sheetFor).join(``);
for(let page of new Set([document,...[...<store>?.windowsStore?.openWindows?.values()??[]].map(opened=>opened.document)])){
let styles=[...page.querySelectorAll(`#fork-theme`)];
if(!sheet)styles.forEach(style=>style.remove());
else if(styles.length)styles.forEach(style=>{style.textContent=sheet});
else page.head.append(Object.assign(page.createElement(`style`),{id:`fork-theme`,textContent:sheet}))}},
keep=()=>{
show();
if(isEmpty(state.colors)&&!state.saved.length)localStorage.removeItem(`fork-theme`);
else localStorage.setItem(`fork-theme`,JSON.stringify(state))},
replace=colors=>{before=state.colors;state.colors=cleaned(colors);keep()};
try{show()}catch(error){logger.error(`fork: couldn't show the saved colors`,error)}
return{parts,resolve,mixed,onTop,
get colors(){return state.colors},
get saved(){return state.saved},
get isEmpty(){return isEmpty(state.colors)},
get canUndo(){return!!before},
isShowing:theme=>JSON.stringify(cleaned(theme))===JSON.stringify(cleaned(state.colors)),
pick(mode,part,color){before=null;state.colors=cleaned({...state.colors,[mode]:{...state.colors[mode],[part]:color}});keep()},
replace,
undo(){replace(before);before=null},
save(name){state.saved=[...state.saved.filter(theme=>theme.name!==name),{name,...cleaned(state.colors)}];keep()},
forget(name){state.saved=state.saved.filter(theme=>theme.name!==name);keep()},
asText:()=>JSON.stringify(state.colors),
fromText(text){
let theme;
try{theme=cleaned(JSON.parse(text))}catch{return!1}
return!isEmpty(theme)&&(replace(theme),!0)}}
})();
""".strip().replace("\n", "")

# Beeper redraws this when macOS or Beeper switches between light and dark.
EDITOR = r"""
{title:`Your Colors`,items:[{type:`custom`,displayName:`Color Editor`,searchKeywords:[`theme`,`custom color`,`accent`,`background`,`sidebar`,`bubble color`,`text color`],component:
<observer>(()=>{
let theme=globalThis.forkTheme,{colorScheme:mode}=<store>.layoutStore,[,redraw]=(0,<react>.useState)(0),[typed,setTyped]=(0,<react>.useState)(``),
colors=theme.colors[mode],shown=theme.resolve(mode),name=typed.trim().slice(0,40),
after=work=>event=>{work(event);redraw(count=>count+1)},
button=(label,work,rest)=>(0,<jsx>.jsx)(`button`,{type:`button`,className:`btn-solid btn-solid-sm btn-solid-secondary`,onClick:after(work),children:label,...rest},label),
line={display:`flex`,flexWrap:`wrap`,alignItems:`center`,gap:8,padding:`1em`},
bubble=(label,color,side)=>(0,<jsx>.jsx)(`span`,{style:{alignSelf:side,background:color,color:side===`end`?theme.onTop(color):shown.textOn(color),borderRadius:14,padding:`5px 11px`},children:label});
return(0,<jsx>.jsxs)(<jsx>.Fragment,{children:[
(0,<jsx>.jsxs)(`div`,{style:{display:`flex`,margin:`1em`,borderRadius:8,overflow:`hidden`,border:`1px solid ${theme.mixed(shown.background,shown.text,15)}`},children:[
(0,<jsx>.jsxs)(`div`,{style:{flex:`0 0 30%`,padding:10,background:shown.sidebar,color:shown.textOn(shown.sidebar)},children:[`Chats `,
(0,<jsx>.jsx)(`span`,{style:{background:shown.accent,color:theme.onTop(shown.accent),borderRadius:9,padding:`1px 6px`,fontSize:11},children:`2`})]}),
(0,<jsx>.jsxs)(`div`,{style:{flex:1,padding:10,display:`flex`,flexDirection:`column`,gap:6,background:shown.background,color:shown.text},children:[
bubble(`Their message`,shown.theirs,`start`),bubble(`My message`,shown.mine,`end`)]})]}),
...Object.entries(theme.parts).map(([part,label])=>{
let chosen=colors[part],adjusted=chosen&&chosen!==shown[part];
return(0,<jsx>.jsx)(`div`,{className:`label-wrapper`,children:(0,<jsx>.jsxs)(`label`,{style:{paddingBlock:9},children:[
(0,<jsx>.jsxs)(`div`,{children:[label,adjusted&&(0,<jsx>.jsx)(`span`,{className:`description-text-no-padding`,style:{marginLeft:8},children:`Adjusted so it stays readable`})]}),
chosen&&button(`Default`,()=>theme.pick(mode,part),{"aria-label":`Use Beeper's color for ${label}`}),
(0,<jsx>.jsx)(`input`,{type:`color`,"aria-label":label,value:chosen??shown[part],onChange:after(event=>theme.pick(mode,part,event.target.value)),
style:{width:44,height:26,padding:2}})]})},part)}),
(0,<jsx>.jsxs)(`form`,{className:`label-wrapper`,style:line,onSubmit:after(event=>{event.preventDefault();if(name&&!theme.isEmpty){theme.save(name);setTyped(``)}}),children:[
(0,<jsx>.jsx)(`input`,{type:`text`,"aria-label":`Theme name`,placeholder:`Name this theme, or paste one`,style:{flex:`1 1 180px`,minWidth:0},value:typed,onChange:event=>setTyped(event.target.value),
onPaste:after(event=>{if(theme.fromText(event.clipboardData.getData(`text`)))event.preventDefault()})}),
button(`Save`,()=>{},{type:`submit`,onClick:void 0,disabled:!name||theme.isEmpty}),
button(`Copy`,()=>{navigator.clipboard.writeText(theme.asText()).then(()=><store>.addToast({text:`Copied. Paste it into the same box on another Mac.`},void 0,`fork-theme`),
()=><store>.addToast({text:`Couldn't copy the theme`},void 0,`fork-theme`))},{disabled:theme.isEmpty}),
theme.canUndo&&button(`Undo`,()=>theme.undo()),button(`Reset`,()=>theme.replace({}),{disabled:theme.isEmpty})]}),
theme.saved.length>0&&(0,<jsx>.jsx)(`div`,{className:`label-wrapper`,style:line,children:theme.saved.map(saved=>(0,<jsx>.jsxs)(`span`,{style:{display:`inline-flex`},children:[
button(saved.name,()=>theme.replace(saved),{"aria-pressed":theme.isShowing(saved),style:theme.isShowing(saved)?{borderColor:`var(--color-primary)`}:void 0}),
button(`×`,()=>theme.forget(saved.name),{"aria-label":`Delete ${saved.name}`})]},saved.name))}),
(0,<jsx>.jsx)(`span`,{className:`description-text`,style:{paddingTop:`1em`},children:`These are your colors for ${mode} mode. To set the other ones, switch the theme above. They're saved on this Mac only.`})]})})}]},
""".strip().replace("\n", "")

# Settings opens in its own window, which can take a moment.
COMMAND = """
{title:`Edit colors`,category:`UI`,keywords:[`theme`,`custom`,`accent`,`background`,`bubble`,`style`],action:()=>{
<window>.openPrefs(<pages>.PREFS_UI,`command_bar`);
let tries=0,reveal=()=>{
let editor=<store>.windowsStore.getWSSByID(`prefs`)?.document.querySelector(`[data-pref-name="Color Editor"]`);
if(editor)editor.scrollIntoView({block:`center`});
else if(++tries<50)setTimeout(reveal,100)};
reveal()}},
""".strip().replace("\n", "")


def theme_editor(change):
    return [
        # Where Beeper loads its custom CSS file, as it starts.
        change(1, r"(?P<start>=class\{constructor\(\)\{)(?P<rest>this\.insertToDOM=async\(\)=>\{let NAME=document\.getElementById\(`custom-css`\)"
                  r".{0,400}?(?P<store>NAME)&&(?P=store)\.windowsStore\?\.syncStylesToSubWindows\(\))",
               "<start>" + THEME + "<rest>"),
        # After the Theme section. The names come from the components for zoom and for light and dark.
        change(1, r"(?P<theme>\(0,(?P<react>NAME)\.useState\)\(0\),NAME=`\$\{NAME\*12\.5\+50\}%`"
                  r".{0,4000}?=(?P<observer>NAME)\(\(\)=>\{let\{setNativeTheme:NAME,nativeThemeSource:NAME\}=(?P<store>NAME)\.localPrefsStore;return\(0,(?P<jsx>NAME)\.jsx\)"
                  r".{0,40000}?\{title:NAME\(`Theme`\),items:\[\{type:`custom`,displayName:NAME\(`Theme Selector`\).{0,400}?\}\]\},)",
               "<theme>" + EDITOR),
        change(1, r"(?P<entry>\{title:NAME\(`Open custom CSS file in editor`\),.{0,1200}?action:(?P<store>NAME)\.beeperClientStore\.logout\}"
                  r".{0,600}?(?P<window>NAME)\.openPrefs\((?P<pages>NAME)\.PREFS_SECRET,`command_bar`\))",
               COMMAND + "<entry>"),
    ]
