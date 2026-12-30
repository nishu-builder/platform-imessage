# Better iMessage for Beeper Desktop

An unofficial fork of [beeper/platform-imessage](https://github.com/beeper/platform-imessage), the library behind iMessage in Beeper Desktop on a Mac. It isn't made or supported by Beeper.

It builds a separate copy of Beeper Nightly on your Mac with the changes below. Your installed Beeper stays as it is.

**[Set it up](../FORK.md)** · [Original README](../readme.md)

## What we've added

| | Beeper Nightly | This fork | Tested in Beeper |
| --- | --- | --- | --- |
| **Photos with text** | Two messages, text first | One iMessage: the photo, then the text | Yes |
| **Photos that are only in iCloud** | A placeholder until you click it | They download when you open a chat or scroll back to them | Opening a chat: yes. Scrolling back: not confirmed yet |
| **Using Messages yourself** | Beeper controls your Messages, and hides it from the Dock and ⌘-Tab | Beeper runs its own hidden Messages, and leaves yours alone | Yes |
| **Updates** | From Beeper | From Beeper, with these changes added on your Mac before installing | Preparing the update: yes. Relaunching into it: not confirmed yet |

### Photos with text

- Beeper and Messages still draw the photo and its text as two bubbles. The recipient gets one message.
- With several attachments, Beeper still sends the text separately.
- It hasn't been tested in replies or SMS chats.

### Photos that are only in iCloud

- Opening a chat downloads up to five missing photos from its last 50 messages. Scrolling back downloads the ones you reach, newest first, with at most ten waiting.
- Videos and unread chats are skipped, and nothing downloads while the screen is locked.
- Without Contacts access, usually only one photo downloads per visit.
- You can [turn this off](../FORK.md#turn-off-photo-downloads).

### Using Messages yourself

- If you open Messages and macOS shows you Beeper's, Beeper leaves that one to you and starts another for itself.
- If Beeper crashes, its hidden Messages is closed the next time Beeper needs one.

### Updates

- When there's a new Nightly, the copy downloads it, adds these changes, runs the tests, and then offers **Relaunch now**. Nothing else runs in the background.
- If the changes don't fit the new version, you keep the one you have. [How updates work](../FORK.md#updates).

## What's in the code

| Change | Where |
| --- | --- |
| Photos with text | [`src/api.ts`](../src/api.ts), [`MessagesController.swift`](../src/IMessage/Sources/IMessage/Messages/MessagesController.swift) |
| Photo downloads | [`PlatformAPI+MissingPhotos.swift`](../src/IMessage/Sources/IMessage/PlatformAPI+MissingPhotos.swift) |
| Separate Messages | [`OwnMessagesRecord.swift`](../src/IMessage/Sources/IMessage/Messages/OwnMessagesRecord.swift), [`MessagesController.swift`](../src/IMessage/Sources/IMessage/Messages/MessagesController.swift) |
| Building and updating the copy | [`scripts/beeper-fork`](../scripts/beeper-fork) |

[See every change on GitHub](https://github.com/beeper/platform-imessage/compare/main...nishu-builder:platform-imessage:main). This repo doesn't include the Beeper app.

Everything else, including the command line tool, comes from the original project and is covered in its [README](../readme.md).
