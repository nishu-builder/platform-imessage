<img src="./icon.png" alt="The Beeper Nishly icon, a rainbow speech bubble" width="128">

# Beeper Nishly

Better iMessage for Beeper Desktop, and a few changes to Beeper itself. This is an unofficial fork of [beeper/platform-imessage](https://github.com/beeper/platform-imessage), the library behind iMessage in Beeper Desktop on a Mac. It isn't made or supported by Beeper.

It builds Beeper Nishly on your Mac: a separate copy of Beeper Nightly with the changes below and its own icon. Your installed Beeper stays as it is.

**[Set it up](../FORK.md)** · [Original README](../readme.md)

## What we've added

| | Beeper Nightly | Beeper Nishly |
| --- | --- | --- |
| **Photos with text** | Two messages, text first | One iMessage: the photo, then the text |
| **Several photos** | A message for each photo, and one for the text | One iMessage with 2 to 10 photos, then the text |
| **Photos that are only in iCloud** | A placeholder until you click it | They download when you open a chat or scroll back to them |
| **Using Messages yourself** | Beeper controls your Messages, and hides it from the Dock and ⌘-Tab | Beeper runs its own hidden Messages, and leaves yours alone |
| **Copying several messages** | Dragging across them copies plain text without names | Dragging across them selects the messages, and copying includes who wrote what |
| **Marking as unread** | From a menu, often without a number | Also ⌥-click a message or a chat, and it always shows a number |
| **Unread filter** | A chat leaves the list as soon as you open it | The chat you have open stays in the list |
| **Searching for yourself in ⌘K** | Your groups come first, because you're in them | Chats with only you come first |
| **⇧⌘N** | A new group | A new chat with disappearing messages |
| **App name and icon** | The icon can be changed on a paid plan | Choose a name, and any picture for the icon, in Settings > Appearance |
| **Colors** | Presets, or a CSS file you write | Also your own, in Settings > Appearance, and the app changes as you pick them |
| **Top of a chat** | A large photo and a Feedback button | A smaller photo and no button |
| **Updates** | From Beeper | From Beeper, with these changes added on your Mac before installing |

### Photos with text

- Beeper and Messages still draw the photo and its text as two bubbles. The recipient gets one message.
- Several photos still go out separately in replies, scheduled messages, and SMS or RCS chats, or if they include a GIF, a video or another file.
- In an RCS chat, Messages itself sends a photo and its text as two messages.

### Photos that are only in iCloud

- Opening a chat downloads up to five missing photos from its last 50 messages. Scrolling back downloads the ones you reach, newest first, with at most ten waiting.
- Scrolling back is the newest part, and hasn't had much use yet.
- Videos and unread chats are skipped, and nothing downloads while the screen is locked.
- Without Contacts access, usually only one photo downloads per visit.
- You can [turn this off](../FORK.md#turn-off-photo-downloads).

### Using Messages yourself

- If you open Messages and macOS shows you Beeper's, Beeper leaves that one to you and starts another for itself.
- If Beeper crashes, its hidden Messages is closed the next time Beeper needs one.

- Messages can still show its own notifications, even after you quit it. If you get two for each message, turn off **Allow notifications** for Messages in System Settings > Notifications. You then won't get any while Beeper is closed.

The changes to Beeper's interface, from here to Updates, are new and haven't had much use yet.

### Copying several messages

- Drag from one message to another, then press ⌘C. Dragging within one message still selects only its text.
- Clicking a message and ⇧-clicking another also works, as it does in Beeper.

### Marking as unread

- ⌥-click a message to mark the chat unread from there. In iMessage, and other networks that Beeper runs on your Mac, that marks the whole chat, but still counts the messages from there.
- ⌥-click a chat in the list to mark it unread. It shows 1 instead of no number.

### Unread filter

- With the filter on, the chat you have open keeps its place in the list. It leaves when you open another one.

### Searching for yourself

- Type "me", or the start of your first, last or full name. Several of your own chats are listed newest first.

### App name and icon

- Open Settings > Appearance > Name and Icon. Use any picture, or the moon icon, where you can turn the face, moon and stars on or off. The Dock icon changes right away. The name, and the icon everywhere else, change after you click "Restart to rename" there. Quitting doesn't rename it.
- Updates keep your choice. A few items in the menus still say Beeper Nightly.
- Beeper's own App Icon setting is separate, and still needs a paid plan.

### Your own colors

- Open Settings > Appearance > Your Colors, or press ⌘K and type "Edit colors". Light and dark mode have separate colors.
- Text and accent colors that would be hard to read are adjusted.
- You can name and save themes, or copy one to another Mac. They're kept on your Mac, and logging out of Beeper deletes them.

### Disappearing messages

- ⇧⌘N lists only accounts that have chats with this setting, such as Signal and WhatsApp. iMessage doesn't have it.
- Messages disappear after 24 hours. You can change that in the chat's info.
- It's a setting of the chat, not of your messages. If you already have a chat with that person, it's turned on there, for both of you.
- In a brand new chat it takes a moment. Wait for Beeper to say it's on before you write.
- ⌘N works as before, and is where to start a new group.

### Updates

- When there's a new Nightly, Beeper Nishly downloads it, adds these changes, runs the tests, and then offers **Relaunch now**. Nothing else runs in the background.
- If Beeper changed a part of its interface that one of these changes needs, that change is left out, and `update.log` says which.
- If the iMessage changes don't fit the new version, you keep the one you have. [How updates work](../FORK.md#updates).

## What's in the code

| Change | Where |
| --- | --- |
| Photos with text | [`src/api.ts`](../src/api.ts), [`MessagesController.swift`](../src/IMessage/Sources/IMessage/Messages/MessagesController.swift) |
| Photo downloads | [`PlatformAPI+MissingPhotos.swift`](../src/IMessage/Sources/IMessage/PlatformAPI+MissingPhotos.swift) |
| Separate Messages | [`OwnMessagesRecord.swift`](../src/IMessage/Sources/IMessage/Messages/OwnMessagesRecord.swift), [`MessagesController.swift`](../src/IMessage/Sources/IMessage/Messages/MessagesController.swift) |
| Changes to Beeper's interface | [`scripts/beeper_fork_interface.py`](../scripts/beeper_fork_interface.py) |
| Your own colors | [`scripts/beeper_fork_themes.py`](../scripts/beeper_fork_themes.py) |
| App name and icon | [`scripts/beeper_fork_identity.py`](../scripts/beeper_fork_identity.py), [`scripts/beeper-fork-icon.swift`](../scripts/beeper-fork-icon.swift) |
| Building and updating the copy | [`scripts/beeper-fork`](../scripts/beeper-fork) |

[See every change on GitHub](https://github.com/beeper/platform-imessage/compare/main...nishu-builder:platform-imessage:main). This repo doesn't include the Beeper app.

Everything else, including the command line tool, comes from the original project and is covered in its [README](../readme.md).
