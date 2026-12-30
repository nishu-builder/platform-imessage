# iMessage improvements for Beeper Desktop

An unofficial fork of [beeper/platform-imessage](https://github.com/beeper/platform-imessage), the library behind iMessage in Beeper Desktop on a Mac. It isn't made or supported by Beeper.

## What it changes

| | Beeper Nightly | This fork | Tested |
| --- | --- | --- | --- |
| Sending a photo with text | Two messages, text first | One iMessage: the photo, then the text | In Beeper |
| Photos that are only in iCloud | A placeholder until you click it | They download when you open a chat or scroll back to them | In Beeper when opening a chat. Scrolling back isn't confirmed yet |
| Using Messages yourself | Beeper controls your Messages, and hides it from the Dock and ⌘-Tab | Beeper runs its own hidden Messages, and leaves yours alone | In Beeper |

- Beeper and Messages still draw the photo and its text as two bubbles. The recipient gets one message.
- With several attachments, Beeper still sends the text separately.
- Text sent with a photo hasn't been tested in replies or SMS chats.
- Opening a chat downloads up to five missing photos from its last 50 messages. Scrolling back downloads the ones you reach, newest first, with at most ten waiting.
- Photo downloads skip videos and unread chats, and don't run while the screen is locked. Without Contacts access, usually only one photo downloads per visit.
- If you open Messages and macOS shows you Beeper's, Beeper leaves that one to you and starts another for itself.
- If Beeper crashes, its hidden Messages is closed the next time Beeper needs one.

## How it works

`scripts/beeper-fork` copies the Beeper Nightly on your Mac to `~/Applications/Beeper Fork Test.app`, swaps in this library, makes a few small edits to the copy's code, and sets it to use its own Messages. This repo doesn't include the Beeper app, and your installed Beeper is never changed.

The copy keeps its data in `~/Library/Application Support/BeeperForkTest`, so it needs its own sign-in and permissions. Beeper treats it as another device.

## Install

You need:

- An Apple silicon or Intel Mac with Messages signed in. Only Apple silicon on macOS 26 has been tested.
- [Beeper Nightly](https://www.beeper.com/download/nightly) in `/Applications`.
- Xcode 26 or later, opened once. Add your Apple Account in Xcode > Settings > Accounts, then Manage Certificates > + > Apple Development. A free account works.
- Node.js 22 or later.

Then:

```sh
git clone https://github.com/nishu-builder/platform-imessage
cd platform-imessage
scripts/beeper-fork --check
node .yarn/releases/yarn-4.14.1.cjs install --immutable
node .yarn/releases/yarn-4.14.1.cjs build:swift
scripts/beeper-fork
```

`--check` says whether your Nightly works with this fork, before you spend time building.

1. Quit every other Beeper app. Two copies would both control Messages.
2. Open `~/Applications/Beeper Fork Test.app` and sign in.
3. Click **Add an account** and add **iMessage** on this device. It doesn't come with your Beeper sign-in.
4. Allow Accessibility, Contacts, Automation and the Messages folder when asked.
5. Send yourself a photo with some text to try it.

To turn off photo fetching, quit the copy and run:

```sh
defaults write com.automattic.beeper.desktop.swift-server BEEPLoadMissingPhotos -bool false
```

## Updates

The copy updates itself like Beeper does. When there's a new Nightly, Beeper downloads it, adds these changes to it, and then offers **Relaunch now**. Nothing else runs in the background, and the Beeper Nightly in `/Applications` isn't involved.

Adding the changes takes a few minutes and happens while you keep using the copy. `scripts/beeper-fork --update`:

1. Checks that Beeper signed the download.
2. Copies the commit you have checked out here to `~/Library/Caches/BeeperForkTest`, and merges in the library version that the new Nightly needs. Your checkout isn't changed.
3. Builds it, and runs the type check and every test.
4. Signs the new copy, and gives it to Beeper's updater to install.

If a step fails, you keep the version you have and Beeper shows **Update failed** with the reason. It tries again with the next Nightly, or when you reopen the copy. Usually that means the fork needs a fix: pull this repo, then reopen the copy.

Keep this folder and Node.js where they are, because updates use them. The build files take about 4.5 GB, and deleting `~/Library/Caches/BeeperForkTest` only makes the next update slower. Passing tests don't prove that sending works, so check a message to yourself after an update.

To rebuild by hand, quit the copy, update Beeper Nightly, pull this repo, and run the commands from `--check` on again. If `--check` says the library versions don't match, merge that release (`git fetch https://github.com/beeper/platform-imessage v0.0.0`, with Nightly's version, then `git merge FETCH_HEAD`), run the tests, and check again. Don't bypass the check: Beeper's code and the library have to match.

## If something goes wrong

- **Activity Monitor shows two Messages**: one is yours and the other is Beeper's. Quitting Beeper closes its own.
- **"Update failed"**: see `update.log` in the logs folder below.
- **"Beeper could not be updated automatically"**: a copy built before it could update itself shows this. Quit it and run `scripts/beeper-fork` again.
- **"This Beeper version is different"**: Beeper changed the code this patches, so `PATCHES` in `scripts/beeper-fork` needs updating.
- **Logs**: `~/Library/Application Support/BeeperForkTest/logs/platform-imessage.log`. They can contain names and phone numbers, so don't post them publicly.

## Uninstall

Sign out in the copy, quit it, then move `~/Applications/Beeper Fork Test.app`, `~/Library/Application Support/BeeperForkTest` and `~/Library/Caches/BeeperForkTest` to the Trash.

## Instructions for agents

If someone asks you to set this up, follow **Install** in order, and stop at the first command that fails. Report its real output.

- Never change, re-sign or delete the Beeper apps in `/Applications`.
- Never send a message or reaction to anyone but the person you're helping. Ask for their own number first, and confirm it.
- Never turn off `BEEPMisfirePrevention`. It stops messages going to the wrong chat.
- Don't sign in, enter codes, or grant macOS permissions for them. Ask them to do those steps.
- Ask them to quit other Beeper apps. Don't quit those apps yourself.
- Don't publish logs, chat contents, names or phone numbers.
- A successful build isn't proof that it works. Confirm a test message by checking that `chat.db` has one new row with both an attachment and the text, or ask them what arrived.

To work on the library itself, run the tests with `node .yarn/releases/yarn-4.14.1.cjs test`.
