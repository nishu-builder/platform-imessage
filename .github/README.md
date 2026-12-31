<img src="./icon.png" alt="The Beeper Nishly icon, a rainbow speech bubble" width="128">

# Beeper Nishly

(downstream of Beeper Nightly, which is downstream of Beeper)

Better iMessage for Beeper Desktop, and a few changes to Beeper itself.

This is an unofficial fork of [beeper/platform-imessage](https://github.com/beeper/platform-imessage), the library behind iMessage in Beeper Desktop on a Mac. It isn't made or supported by Beeper.

It builds Beeper Nishly on your Mac: a separate copy of Beeper Nightly with the changes below and its own icon. Your installed Beeper stays as it is.

**[Set it up](../FORK.md)** · [Original README](../readme.md)

## Added features

<picture><source media="(prefers-color-scheme: dark)" srcset="./features-dark.svg"><img src="./features-light.svg" alt="Pictures of the app, with made-up chats, showing some of the added features: text and photos sent as one message, marking a chat unread from any message, copying several messages, finding your own chat, your own colors, and free app icons" width="100%"></picture>

### iMessage

- **Send text with a photo, video or file, and it arrives as one message.** Regular Beeper sends two, with the text first.
- **Send up to 10 photos at once, with or without text, and they arrive as one message too.** This doesn't work yet for replies, scheduled messages, or SMS and RCS chats, or if one of them is a GIF, a video or another file. Those still go out one by one.
- **Photos that are only in iCloud load by themselves** when you open a chat or scroll up. In regular Beeper you have to click each one.
- **You can use Messages while Beeper is open.** Beeper runs its own hidden copy, so it no longer takes over yours or hides it from the Dock and ⌘-Tab.
- **Chats you read on your phone show as read in Beeper too.** Some used to stay unread.

You'll still see a photo and its text as two bubbles, in Beeper and in Messages. That's just how they're drawn. In RCS chats, though, Messages really does send two.

Photos won't load by themselves in unread chats or while your screen is locked, and videos never do. If you haven't given Beeper access to Contacts, you'll usually get one photo each time you open a chat. You can also [turn this off](../FORK.md#turn-off-photo-downloads).

If you get two notifications for every message, one is from Messages, which can send them even after you quit it. Turn it off in System Settings > Notifications > Messages. You then won't get any while Beeper is closed.

### Getting around

- **Drag across messages to select them, then press ⌘C.** The copied text says who wrote what.
- **⌥-click a message to mark the chat unread from there,** like in Slack. ⌥-click a chat in the left bar to mark it unread too.
- **Chats you mark unread show a number:** how many you've received from the message you clicked on, or 1 if you clicked the chat.
- **The chat you're reading stays put when you filter by unread.** It used to vanish as soon as you clicked it.
- **Search for "me" or your own name in ⌘K and your chats with yourself come up first,** not every group you're in.
- **Press ⇧⌘N to start a chat with disappearing messages.** ⌘N still starts a regular chat or a group.

Disappearing messages work in apps that have them, like Signal and WhatsApp, but not in iMessage. They're deleted after 24 hours, which you can change in the chat's info. If you already have a chat with that person, this turns it on there, for both of you. In a new chat, wait until Beeper says it's on before you write.

### Making it yours

- **Call the app whatever you want.** Go to Settings > Appearance > App Name, type a name and click "Restart to rename".
- **Pick an app icon for free.** They're under Settings > Appearance > Beeper Nishly Icons: the bubble on six backgrounds, a sleepy moon icon, or any picture you add.
- **Pick your own colors and watch the app change as you do.** Go to Settings > Appearance > Your Colors. You can save themes and copy them to another Mac.
- **Chats have a smaller photo at the top, and the Feedback button is gone.**

Your name and icon survive updates, though a few menu items still say Beeper Nightly. Your themes are saved on your Mac, and logging out of Beeper deletes them. Beeper's own icons, under App Icon, still need a paid plan.

### Updates

When a new Beeper Nightly comes out, Beeper Nishly downloads it, adds all of this back in, runs the tests and shows **Relaunch now**. If something on this page stops working with a new version, it's left out until we fix it. If the iMessage part stops working, you stay on the version you have. [More about updates](../FORK.md#updates)

Most of this is new, so expect a few rough edges.

## What's in the code

| Change | Where |
| --- | --- |
| Sending photos and text together | [`src/api.ts`](../src/api.ts), [`MessagesController.swift`](../src/IMessage/Sources/IMessage/Messages/MessagesController.swift) |
| Loading photos from iCloud | [`PlatformAPI+MissingPhotos.swift`](../src/IMessage/Sources/IMessage/PlatformAPI+MissingPhotos.swift) |
| Chats read on another device | [`IMDatabase+Unreads.swift`](../src/IMessage/Sources/IMDatabase/Database/IMDatabase+Unreads.swift), [`EventWatcher+Unreads.swift`](../src/IMessage/Sources/IMessage/EventWatcher/EventWatcher+Unreads.swift) |
| Beeper's own copy of Messages | [`OwnMessagesRecord.swift`](../src/IMessage/Sources/IMessage/Messages/OwnMessagesRecord.swift), [`MessagesController.swift`](../src/IMessage/Sources/IMessage/Messages/MessagesController.swift) |
| Changes to Beeper's interface | [`scripts/beeper_fork_interface.py`](../scripts/beeper_fork_interface.py) |
| Your own colors | [`scripts/beeper_fork_themes.py`](../scripts/beeper_fork_themes.py) |
| App name and icon | [`scripts/beeper_fork_identity.py`](../scripts/beeper_fork_identity.py), [`scripts/beeper-fork-icon.swift`](../scripts/beeper-fork-icon.swift) |
| Building and updating the copy | [`scripts/beeper-fork`](../scripts/beeper-fork) |
| Taking the pictures above, with made-up chats | [`scripts/readme-pictures`](../scripts/readme-pictures/take.mjs) |

[See every change on GitHub](https://github.com/beeper/platform-imessage/compare/main...nishu-builder:platform-imessage:main). This repo doesn't include the Beeper app.

Everything else, including the command line tool, comes from the original project and is covered in its [README](../readme.md).
