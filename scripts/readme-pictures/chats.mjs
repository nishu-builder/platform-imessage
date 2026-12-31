// The made-up chats in the README's pictures. Nobody here is real.
//
// Beeper reads these from `agent-sync.json` when it's started with BEEPER_AGENT_HARNESS=true, a
// switch of its own that skips signing in. They're in the form that its server would send.

export const ME = '@robin:beeper.local'
const MY_NAME = 'Robin Vale'

const NETWORKS = { imessagego: 'iMessage', signal: 'Signal', whatsapp: 'WhatsApp' }

const PEOPLE = {
  maya: 'Maya Torres', sam: 'Sam Okafor', lena: 'Lena Park', mom: 'Mom',
  jules: 'Jules Moreau', dev: 'Dev Anand', ana: 'Ana Lima', robin: MY_NAME,
}

// `ago` is how many minutes ago the last message came. `unreadFrom` is the message that the chat
// was marked unread from.
const CHATS = [
  { name: 'Maya Torres', network: 'imessagego', people: ['maya'], ago: 6, messages: [
    ['maya', 'Morning! How was the hike?'], ['me', 'So good. My legs are done though'], ['maya', 'Ha, worth it'],
    ['maya', 'Are you free Friday?'], ['me', 'I think so, why?'], ['maya', 'Dinner at 7?'], ['me', 'Yes! Where?'],
    ['maya', 'The noodle place on 5th'], ['maya', 'I’ll book a table'], ['maya', 'Bring Sam!']] },
  { name: 'Trip crew', network: 'imessagego', people: ['maya', 'sam', 'lena'], ago: 31, messages: [
    ['lena', 'Cabin is booked for the 14th'], ['sam', 'Who has the tent?'], ['me', 'I do. Stove too'], ['sam', 'Legend']] },
  { name: 'Jules Moreau', network: 'signal', people: ['jules'], ago: 58, messages: [
    ['me', 'Train gets in at 4:10'], ['jules', 'I’ll meet you by the big clock']] },
  { name: MY_NAME, network: 'imessagego', people: ['robin'], ago: 95, messages: [
    ['me', 'Passport renewal, Tuesday'], ['me', 'Ask Lena for the cabin wifi']] },
  { name: 'Mom', network: 'imessagego', people: ['mom'], ago: 150, messages: [
    ['mom', 'Did the package come?'], ['me', 'Yes, thank you!!'], ['mom', 'Call me later']] },
  { name: 'Book club', network: 'whatsapp', people: ['dev', 'ana'], ago: 420, messages: [
    ['ana', 'Chapter 6 by Sunday?'], ['me', 'Sunday works'], ['dev', 'I’m two chapters behind']] },
  { name: 'Sam Okafor', network: 'imessagego', people: ['sam'], ago: 1500, messages: [
    ['me', 'Sent you the photos'], ['sam', 'These are great, thanks!']] },
  { name: 'Dev Anand', network: 'whatsapp', people: ['dev'], ago: 2900, messages: [
    ['me', 'Still have that extra ticket?'], ['dev', 'It’s yours']] },
]

const MINUTE = 60_000

/** What Beeper's server would send for these chats. `unreadFrom` marks the first chat unread from that message. */
export function sync(unreadFrom) {
  let order = 0
  const event = (room, type, sender, time, content, state) => ({
    type, sender, content, room_id: room, event_id: `$${++order}`, origin_server_ts: time,
    unsigned: { 'com.beeper.hs.order': order }, ...(state === undefined ? {} : { state_key: state }),
  })
  const rooms = CHATS.map((chat, index) => {
    const room = `!chat${index}:beeper.local`
    const bot = `@${chat.network}bot:beeper.local`
    const user = person => (person === 'me' ? ME : `@${chat.network}_${person}:beeper.local`)
    const first = Date.now() - (chat.ago + chat.messages.length * 2) * MINUTE
    const add = (type, content, state = '') => event(room, type, bot, first - MINUTE, content, state)
    const kind = chat.people.length > 1 ? 'group_dm' : 'dm'
    const state = [
      add('m.room.create', { creator: bot, room_version: '10' }),
      add('m.bridge', {
        bridgebot: bot, protocol: { id: chat.network, displayname: NETWORKS[chat.network] },
        channel: { id: `chat${index}`, displayname: chat.name, 'fi.mau.receiver': 'robin' },
        'com.beeper.bridge_name': chat.network, 'com.beeper.room_type': kind, 'com.beeper.room_type.v2': kind,
      }, chat.network),
      add('m.room.member', { membership: 'join', displayname: MY_NAME }, ME),
      ...chat.people.map(person => add('m.room.member', { membership: 'join', displayname: PEOPLE[person] }, user(person))),
      add('m.room.name', { name: chat.name }),
      add('m.room.power_levels', { users: { [ME]: 50 }, events_default: 0, state_default: 50 }),
      add('com.beeper.room_features', {}),
    ]
    const timeline = chat.messages.map(([person, body], place) =>
      event(room, 'm.room.message', user(person), first + place * 2 * MINUTE, { msgtype: 'm.text', body }))
    const unread = index === 0 && unreadFrom ? timeline.findIndex(message => message.content.body === unreadFrom) : -1
    const lastRead = timeline.at(unread < 0 ? -1 : unread - 1)
    const read = { ts: Date.now(), 'com.beeper.hs.order': lastRead.unsigned['com.beeper.hs.order'] }
    return {
      type: 0, room_id: room, state, timeline,
      ephemeral: [{ type: 'm.receipt', content: { [lastRead.event_id]: { 'm.read': { [ME]: read } } } }],
      account_data: [
        { type: 'm.fully_read', content: { event_id: lastRead.event_id } },
        ...(unread < 0 ? [] : [{ type: 'm.marked_unread', content: { unread: true, ts: Date.now() } }]),
      ],
    }
  })
  return [{ total_room_count: rooms.length, data: { rooms, account_data: [] } }]
}

/** The rows that make Beeper's own database look signed in, to a server that doesn't exist. */
export function signedIn(theme) {
  const account = (type, name) => ({
    bridgeID: type, accountID: type === 'hungryserv' ? ME : 'robin', displayName: MY_NAME, disabled: false,
    bridge: { provider: 'cloud', state: 'RUNNING', type, info: {} }, network: { displayName: name, name },
    profile: { name: MY_NAME, username: 'robin' }, state: { state: 'CONNECTED', shouldShowErrorToUser: false },
  })
  const secrets = ['master_key', 'self_signing_key', 'user_signing_key', 'megolm_backup_key', 'recovery_code']
  return {
    beeperState: {
      user_id: ME, device_id: 'SAMPLE', access_token: 'sample', homeserver: 'https://matrix.beeper.local',
      verified: true, subscription_required: false, secret_storage: true, cross_signing: true,
      secrets: Object.fromEntries(secrets.map(name => [name, true])), key_backup: true, key_backup_exists: true,
      initialized: true, early_initialized: true, first_sync_done: true, has_backed_up_code: true,
      crypto_reset_required: false, crashed: false,
    },
    bridgeAccounts: [account('hungryserv', 'Beeper'), ...Object.entries(NETWORKS).map(([type, name]) => account(type, name))],
    userProfile: { fullName: MY_NAME },
    localPrefs: { app_locale: 'en', has_seen_touch_id: true, auto_login_item_set: true, native_theme_source: theme },
    firstSyncAt: Date.now() - 30 * 24 * 60 * MINUTE,
  }
}
