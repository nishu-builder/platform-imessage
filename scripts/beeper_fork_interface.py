"""Changes to Beeper's own interface, which scripts/beeper-fork adds to the copy.

Each feature is a list of (expected count, pattern, replacement). Beeper renames its variables in
every build, so NAME matches any variable, and <name> in a replacement is what (?P<name>...) found.
Beeper's variables have up to three letters, so the ones added here have more.
If any part of a feature doesn't fit a version of Beeper, the whole feature is left out.
"""
import re

from beeper_fork_identity import name_and_icon
from beeper_fork_themes import theme_editor

NAME = r"[\w$]+"


def change(count, pattern, replacement):
    def fill(match):
        groups = {name: value.decode() for name, value in match.groupdict().items()}
        return re.sub(r"<(\w+)>", lambda name: groups[name[1]], replacement).encode()
    return count, re.compile(pattern.replace("NAME", NAME).encode(), re.S), fill


# Beeper can only mark a chat unread from a certain message on networks that it bridges. For the
# others, such as iMessage, this marks the whole chat, and counts the messages as Beeper does. A chat
# that was marked unread without a number shows 1.
MARK_UNREAD = [
    change(1, r"(?P<start>NAME=\(0,NAME\.useCallback\)\((?P<event>NAME)=>\{if\(NAME\)return;)"
              r"(?P<rest>let NAME=(?P<gallery>NAME)\?(?P=gallery)\.every\(.{0,80}?NAME=\((?P=gallery)\?\?\[(?P<message>NAME)\]\)\.map"
              r".{0,1200}?\.UNDO_SEND_ON_PENDING_CLICK\]&&(?P<chat>NAME)\.isMessageQueued\()",
           "<start>if(<event>.altKey){<event>.preventDefault();"
           "<chat>.markUnreadFrom((<gallery>??[<message>])[0]).catch(()=>{});return}<rest>"),
    change(2, r"async markUnreadFrom\((?P<message>NAME)\)\{",
           "async markUnreadFrom(<message>){if(!this.canMarkUnreadFromMessage){this.preventAutoMarkAsRead=!0;"
           "let marking=this.markAsUnread(),from=Number((this.messages.get(<message>.id)??<message>).sortKey);"
           "this.unreadCount=Math.max(1,this.messages.getArray().filter(message=>Number(message.sortKey)>=from"
           "&&!message.isDeleted&&message.extra?.countsAsUnread&&!message.isSender).length);return marking}"),
    change(2, r"(?P<start>unread:(?:!NAME&&)?(?P<chat>NAME)\.showsAsUnread,unreadCount:(?:NAME\?0:)?)(?P=chat)\.unreadCount,",
           "<start>(<chat>.unreadCount||+!!<chat>.isMarkedUnread),"),
    change(1, r"(?P<start>NAME=\(0,NAME\.useCallback\)\((?P<event>NAME)=>\{)"
              r"(?P<rest>if\(NAME\?\.\(\),(?P<reminder>NAME)\)\{if\((?P=event)\.metaKey\|\|(?P=event)\.shiftKey\)"
              r"return (?P<window>NAME)\.extendReminderItemSelection\(.{0,200}?\}else NAME\((?P<chat>NAME),(?P=window),\{e:(?P=event)\}\)\})",
           "<start>if(<event>.altKey){<chat>.preventAutoMarkAsRead=!0;<window>.threadController.setAllThreadsUnread([<chat>]);return}<rest>"),
]

# Dragging across messages selects those messages, so that copying them includes who wrote what.
# The list only keeps nearby messages on the page, so this remembers where the drag started.
SELECT_BY_DRAGGING = """
(0,<react>.useEffect)(()=>{
let listElement=<list>.current,page=listElement?.ownerDocument;
if(!listElement)return;
let idsAt=node=>{
let element=(node?.nodeType===1?node:node?.parentElement)?.closest(`[data-fork-ids]`);
return element&&listElement.contains(element)?JSON.parse(element.dataset.forkIds):null},
start=event=>{<scope>.forkDrag=event.button||event.altKey||event.metaKey||event.shiftKey?null:{ids:idsAt(event.target)}},
finish=event=>{
let drag=<scope>.forkDrag,text=page.getSelection();
<scope>.forkDrag=null;
if(!drag||<scope>.locked||text?.type!==`Range`)return;
let from=drag.ids??idsAt(text.anchorNode),until=idsAt(event.target)??idsAt(text.focusNode);
if(!from||!until||from[0]===until[0])return;
page.defaultView.setTimeout(()=>{
let places=[...from,...until].map(messageID=><messages>.findIndex(message=>message.id===messageID)).filter(place=>place>=0);
if(places.length<2)return;
text.removeAllRanges();
<scope>.selectOnly(<messages>.slice(Math.min(...places),Math.max(...places)+1).map(message=>message.id));
<scope>.lastSelectedID=from[0]})};
listElement.addEventListener(`mousedown`,start,!0);
page.addEventListener(`mouseup`,finish,!0);
return()=>{listElement.removeEventListener(`mousedown`,start,!0);page.removeEventListener(`mouseup`,finish,!0)}}),
""".strip().replace("\n", "")

COPY = [
    change(1, r"(?P<before>let NAME=(?P<gallery>NAME)\?(?P=gallery)\.every\(.{0,80}?NAME=\((?P=gallery)\?\?\[(?P<message>NAME)\]\)\.map"
              r".{0,2500}?`div`,\{ref:NAME,)(?P<after>style:\{\"--message-gap-below\")",
           '<before>"data-fork-ids":JSON.stringify((<gallery>??[<message>]).map(({id})=>id)),<after>'),
    change(1, r"(?P<before>selectRange:\(NAME,NAME\)=>(?P<scope>NAME)\.selectRange\((?P<messages>NAME),NAME,NAME\).{0,300}?)"
              r"(?P<effect>\(0,(?P<react>NAME)\.useEffect\)\(\(\)=>\{NAME\.focusScopes\.claimPending\((?P=scope),NAME\)\}\),)"
              r"(?=.{0,9000}?ref:(?P<list>NAME),className:`messages-list-scrolling-container)",
           "<before><effect>" + SELECT_BY_DRAGGING),
    change(1, r"(?P<copy>this\.copySelection=\((?P<selection>NAME),(?P<chat>NAME),(?P<source>NAME)\)=>\{.{0,250}?"
              r"NAME\((?P=chat),(?P=selection)\.messages,`copy`,(?P=source)\))\}",
           "<copy>,<selection>.messages.length>1&&this.rs.addToast({text:`Copied ${<selection>.messages.length} messages`},void 0,`fork-copied`)}"),
]

# Beeper opens a new group with ⇧⌘N, without listing it as a shortcut. New Group is also on the
# ⌘N screen. The timer is a setting of the chat, so it can only be set once the chat exists.
DISAPPEARING_CHAT = """
this.createChatFromDraft=async(draftID,...rest)=>{
let draft=this.draftChats.get(draftID),wanted=draft?.disappearing,account=draft?.account,
chat=await this.forkCreateChatFromDraft(draftID,...rest);
if(wanted&&chat)this.forkSetTimer(chat,account);
return chat},
this.forkSetTimer=async(chat,account)=>{
let latest=()=>account.normalInbox.getThread(chat.id)??chat,
toast=<root>.addToast({text:`Turning on disappearing messages...`},-1),result;
try{
for(let tries=0;tries<75&&!latest().supportsChangingDisappearingTime;tries++)await new Promise(done=>setTimeout(done,200));
chat=latest();
if(chat.disappearingTimer?.timer)result=`Disappearing messages were already on in this chat`;
else if(chat.supportsChangingDisappearingTime){
let {types,timers}=chat.roomFeatures.disappearing_timer??{},oneDay=864e5,timer=!timers?.length||timers.includes(oneDay)?oneDay:timers[0];
await chat.updateThread(`disappearingTimer`,{type:types?.[0]??`after_send`,timer});
result=`New messages in this chat disappear after ${timer===oneDay?`24 hours`:`the time shown in its info`}`}
}catch(error){logger.error(`fork: couldn't set the disappearing timer`,error)}
<root>.removeToast(toast);
<root>.addToast({text:result??`Disappearing messages are off: Beeper couldn't turn them on in this chat`},result?void 0:-1)},
this.forkCreateChatFromDraft=<create>
""".strip().replace("\n", "")

NEW_DISAPPEARING_CHAT = [
    change(1, r"displayName:\(\)=>NAME\(`Chat: Create New Group`\)(?P<group>,group:\(\)=>NAME\(`Chats`\)),disabled:!0\}",
           "displayName:()=>`Chat: Start Disappearing Chat`<group>}"),
    change(1, r"showCreateNewChatMode\(`hotkey`,`group`\)", "showCreateNewChatMode(`hotkey`,`disappearing`)"),
    change(1, r"(?P<group>\{title:NAME\(`Create new group`\),action:\(\)=>(?P<window>NAME)\.cmdBarViewStore\.showCreateNewChatMode\(`command_bar`,`group`\)),"
              r"(?P<hotkey>hotkey:NAME\.CREATE_NEW_GROUP),(?P<rest>keywords:\[[^\]]*\]\},)",
           "<group>,<rest>{title:`Create new disappearing chat`,action:()=><window>.cmdBarViewStore.showCreateNewChatMode(`command_bar`,`disappearing`),"
           "<hotkey>,keywords:[`compose`,`incognito`,`secret`,`chat`]},"),
    change(1, r"this\.showCreateNewChatMode=\((?P<source>NAME),(?P<type>NAME)=`single`,(?P<search>NAME)\)=>\{"
              r"let (?P<draft>NAME)=(?P<create>NAME\.startNewChatStore\.createDraft\(\{thread:\{type:(?P=type)\},searchTerm:(?P=search)\}\));",
           "this.showCreateNewChatMode=(<source>,<type>=`single`,<search>)=>{let disappearing=<type>===`disappearing`;"
           "if(disappearing)<type>=`single`;let <draft>=<create>;if(disappearing)<draft>.disappearing=!0;"),
    # Only offer accounts that support it: their chats say so.
    change(1, r"(?P<accounts>(?P<thread>NAME)\.type===`group`\?(?P<all>NAME)\.filter\(NAME=>NAME\.canCreateGroupChat\):(?P=all)\.filter\(NAME=>NAME\.canCreateChat\))"
              r",\[(?P<uses>(?P=all),NAME,(?P=thread))\]\)(?P<between>,\{commands:NAME\}=.{0,900}?key:`snc-new-group`.{0,200}?updateThread\((?P<draft>NAME)\.id,\{type:`group`\}\)\}\}\)),"
              r"(?P<others>NAME\.features\[NAME\.BLASTS\]\.show&&(?P<rows>NAME)\.push\()"
              r"(?P<middle>.{0,1200}?return\[\.\.\.(?P=rows),\.\.\.(?P<commands>NAME)\])",
           "(<accounts>).filter(account=>!<draft>.disappearing||account.provisioningCapabilities?.group?.disappear?.allowed||"
           "[...account.normalInbox.threadsMap.values()].some(chat=>chat.supportsChangingDisappearingTime)),[<uses>,<draft>.disappearing])<between>;"
           "if(<draft>.disappearing)return[{key:`fork-disappearing`,title:`Disappearing chat: only shows accounts that support it`,disabled:!0,extra:{isHeading:!0}},"
           "...<rows>,...<commands>];<others><middle>"),
    change(1, r"(?P<button>onClick:NAME,disabled:!NAME\((?P<draft>NAME)\),children:\[)(?P<label>NAME\.type===`group`\?NAME\(`Start group chat`\):NAME\(`Start chat`\)),",
           "<button><draft>.disappearing?`Start disappearing chat`:<label>,"),
    change(1, r"(?P<before>(?P<root>NAME)\.addToast\(\{text:NAME\(`None of the selected chats can receive this file`\)\}.{0,6000}?)"
              r"this\.createChatFromDraft=(?P<create>async\()", "<before>" + DISAPPEARING_CHAT),
]

SMALLER_PHOTO = [
    change(1, r"(?P<photo>className:`thread-header-avatar`,children:\(0,NAME\.jsx\)\(NAME,\{thread:NAME,size:)40\}", "<photo>24}"),
]

# The feedback form still opens from its shortcut.
NO_FEEDBACK_BUTTON = [
    change(1, r"return!NAME\.prefsStore\.prefs\[NAME\.SHOW_SEND_FEEDBACK_BUTTON\]&&!(?P<open>NAME)\?null", "return!<open>?null"),
]

# Searching for "me" or your own name finds the groups you're in too, newest first. This puts the
# chats with only you above them. iMessage doesn't always mark your own number or email as yours, so
# this compares it with the ones on your accounts and the ones your chats use.
CHATS_WITH_YOURSELF = r"""
this.executeSearchThreads=()=>{
this.forkSearchThreads();
try{
let selfChats=this.forkFindSelfChats(this.searchTerm),others=chats=>chats.filter(chat=>!selfChats.includes(chat));
if(!selfChats.length)return;
this.threadResults=[...selfChats,...others(this.threadResults)];
this.threadParticipantResults=others(this.threadParticipantResults)
}catch(error){logger.error(`fork: couldn't find the chats with yourself`,error)}},
this.forkFindSelfChats=typed=>{
let simplify=text=>(text??``).normalize(`NFD`).replace(/\p{M}/gu,``).toLowerCase().trim().replace(/\s+/g,` `),query=simplify(typed);
if(query.length<2)return[];
let {accountsStore,allThreads,userProfileStore,contacts}=this.rootStore,
accountUsers=[...accountsStore.accountsMap.values()].map(account=>account.user),
ownUsers=[...accountUsers,...allThreads.map(chat=>chat.participants.find(person=>person.isSelf))].filter(Boolean),
ownAddresses=[...new Set(ownUsers.flatMap(user=>[user.phoneNumber,user.email,...(user.displayText??``).split(`, `)]))]
.filter(address=>/^(\+?[\d\s().-]{7,}|[^\s@]+@[^\s@]+)$/.test(address??``)),
ownNames=[userProfileStore.profile.fullName,...accountUsers.map(user=>user?.fullName===user?.id?null:user?.fullName),
...ownAddresses.map(address=>contacts.getEnrichedUser(address.includes(`@`)?{email:address}:{phoneNumber:address})).flatMap(user=>[user.fullName,user.nickname])]
.filter(name=>name&&!name.includes(`@`)&&name!==`Network User`).map(name=>simplify(name).split(/[^\p{L}\p{N}'’.-]+/u).filter(Boolean));
if(query!==`me`&&!ownNames.some(words=>words.some((word,place)=>/\p{L}/u.test(word)&&words.slice(place).join(` `).startsWith(query))))return[];
let comparable=address=>address.includes(`@`)?address.toLowerCase():address.replace(/\D/g,``),
ownComparable=new Set(ownAddresses.map(comparable)),
isYou=(person,chat)=>{
let userID=chat.accountStore.user?.id,name=person.id.split(`:`)[0];
return person.isSelf||[chat.currentUserID,userID].includes(person.id)||!!userID&&(name===`@${userID}`||name.endsWith(`_${userID}`))||
[person.phoneNumber,person.email].some(address=>address&&ownComparable.has(comparable(address)))},
isOnlyYou=chat=>{
let people=chat.participants.filter(person=>!/^@([a-z0-9-]{1,32}bot:beeper\.local$|_bridgebot:)/.test(person.id));
return chat.type===`single`&&!/^!(updates|tips):beeper\.local$/.test(chat.id)&&!chat.extra?.bridge?.[`com.beeper.is_bridge_bot_room`]&&
(people.length?people.every(person=>!person.hasExited&&isYou(person,chat)):!!chat.extra?.isNoteToSelf)};
return this.threadSearcher.searchableThreads
.filter(chat=>chat.hasAllMembers!==!1&&chat.roomThreads.length&&chat.roomThreads.every(isOnlyYou))
.sort((earlier,later)=>(later.sortTimestamp??0)-(earlier.sortTimestamp??0))},
this.forkSearchThreads=()=>{
""".strip().replace("\n", "")

SELF_CHATS_FIRST = [
    change(1, r"this\.executeSearchThreads=\(\)=>\{(?P<search>if\(this\.searchTerm!==void 0&&\("
              r"this\.threadResults=this\.threadSearcher\.search\(this\.searchTerm\),"
              r"this\.threadParticipantResults=this\.threadSearcher\.searchByParticipants\(this\.searchTerm\),)",
           CHATS_WITH_YOURSELF + "<search>"),
]

# Beeper makes one message for each photo. This hands them over together, for `sendPhotos` in the library.
# Only sending uses it, so scheduled messages, replies and other networks keep one message for each.
SEVERAL_PHOTOS = [
    change(1, r"getMessageContents\(\)\{(?P<before>let (?P<text>NAME)=NAME\(this\.roomFeatures\?\.formatting,this\.typedJSON,.{0,600}?"
              r"(?P<files>NAME)=\[\.\.\.this\.attachments\.values\(\)\],(?P<content>NAME)=\{text:(?P=text),[^{}]{0,300}\};"
              r"if\((?P=text)&&(?P=files)\.length===1&&NAME\((?P=files)\[0\],this\.roomFeatures,(?P=text)\)\)"
              r"return\[\{\.\.\.(?P=content),\.\.\.(?P<fields>NAME)\((?P=files)\[0\]\)\}\];)",
           "getMessageContents(chat){<before>if(chat?.platformName===`imessage`&&!chat.accountStore.isBridgedPlatform&&!chat.extra?.isSMS&&!chat.openReplyThread&&"
           "!this.quotedMessage&&!this.restoredQuotedEventID&&!this.sendLaterConfig&&!this.editingMessageID&&<files>.length>1&&<files>.length<=10&&"
           "<files>.every(photo=>photo.filePath&&photo.mimeType?.startsWith(`image/`)&&photo.mimeType!==`image/gif`&&!photo.isGif&&!photo.stickerID))"
           "return[{...<content>,...<fields>(<files>[0]),otherPhotos:<files>.slice(1).map(photo=><fields>(photo))}];"),
    # A chat, and several chats shown as one.
    change(2, r"for\(let (?P<content>NAME) of this\.getMessageContents\(\)\)\{",
           "for(let <content> of this.composerStore.getMessageContents(this.composeTarget)){"),
    # Undoing a send, retrying after a restart, and deleting temporary files all use this list.
    change(1, r"(?P<list>NAME)=(?P<attachments>NAME)\((?P<content>NAME)\)\|\|\[\];(?P<after>return\{text:(?P=content)\.text,threadRootEventID:)",
           "<list>=[<content>,...<content>.otherPhotos??[]].flatMap(photo=><attachments>(photo)||[]);<after>"),
]

# Opening a chat marks it as read, so it left the unread list while you were still in it. The set is
# passed on because the same checks count the chats in the filter menu, which shouldn't change.
KEEP_OPEN_CHAT_IN_UNREAD = [
    change(1, r"(?P<filter>\[NAME\.UNREAD\]:)(?P<chat>NAME)=>(?P=chat)\.isUnread,",
           "<filter>(<chat>,view,filters)=><chat>.isUnread||filters===view.threadsFilters&&view.selectedThread===<chat>,"),
    change(2, r"(?P<start>if\((?P<filters>NAME)\.size>0\)\{let NAME=!1;for\(let (?P<filter>NAME) of (?P=filters)\)"
              r"if\(NAME\.FILTER_CHECKS\[(?P=filter)\]\(NAME,this)\)", "<start>,<filters>)"),
]

FEATURES = {
    "several photos in one iMessage": SEVERAL_PHOTOS,
    "option-click to mark unread": MARK_UNREAD,
    "the open chat staying in the unread list": KEEP_OPEN_CHAT_IN_UNREAD,
    "easier copying of several messages": COPY,
    "⇧⌘N for a disappearing chat": NEW_DISAPPEARING_CHAT,
    "a smaller photo above the chat": SMALLER_PHOTO,
    "no Feedback button": NO_FEEDBACK_BUTTON,
    "chats with yourself first in search": SELF_CHATS_FIRST,
    "a color editor": theme_editor(change),
    "choosing the name and icon": name_and_icon(change),
}
