# iMessage improvements for Beeper Desktop

An unofficial fork of [beeper/platform-imessage](https://github.com/beeper/platform-imessage), the library behind iMessage in Beeper Desktop on a Mac. It isn't made or supported by Beeper.

## What it changes

| | Beeper Nightly | This fork | Tested |
| --- | --- | --- | --- |
| Sending a photo with text | Two messages, text first | One iMessage: the photo, then the text | In Beeper |
| Photos that are only in iCloud | A placeholder until you click it | Opening a chat fetches up to five of the newest from its last 50 messages | From the command line only |

- Beeper and Messages still draw the photo and its text as two bubbles. The recipient gets one message.
- With several attachments, Beeper still sends the text separately.
- Text sent with a photo hasn't been tested in replies or SMS chats.
- Photo fetching skips videos and unread chats, and waits while you're using Messages or the screen is locked. Without Contacts access it usually fetches one photo per visit.

## How it works

`scripts/beeper-fork` copies the Beeper Nightly on your Mac to `~/Applications/Beeper Fork Test.app`, swaps in this library, and makes three small edits to the copy's code. This repo contains no Beeper app code to download, and your installed Beeper is never changed.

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

## When Nightly updates

The copy doesn't follow Nightly. To move it to a newer one, quit it, pull this repo, and run the commands from `--check` on again. Your sign-in is kept.

If `--check` says the library versions don't match, Nightly has moved to a newer library than this fork. Merge that release (`git fetch https://github.com/beeper/platform-imessage v0.0.0`, with Nightly's version, then `git merge FETCH_HEAD`), run the tests, and check again. Don't bypass the check: Beeper's code and the library have to match.

## If something goes wrong

- **"Multiple Messages instances are running"**: a tool such as `imessage-cli` left an extra Messages process. Quit Messages and any extra copies, then retry.
- **Messages is missing from the Dock and ⌘-Tab**: Beeper hides it while using it. Open it from Spotlight.
- **"This Beeper version is different"**: Beeper changed the code this patches, so `PATCHES` in `scripts/beeper-fork` needs updating.
- **Logs**: `~/Library/Application Support/BeeperForkTest/logs/platform-imessage.log`. They can contain names and phone numbers, so don't post them publicly.

## Uninstall

Sign out in the copy, quit it, then move `~/Applications/Beeper Fork Test.app` and `~/Library/Application Support/BeeperForkTest` to the Trash.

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
