import Foundation
import IMDatabase
@testable import IMessage
import PlatformSDK
import Testing

// Messages that were read on another device: Messages marks them as read here,
// but leaves the chat's own last-read time behind.

private let second = 1_000_000_000
private let start = 800_000_000 * second

private func milliseconds(_ date: Int) -> Double {
    Double(date / 1_000_000) + 978_307_200_000
}

private extension ChatDatabaseFixture {
    func receive(rowID: Int, isRead: Bool) throws -> Int {
        let date = start + rowID * second
        try insertMessage(rowID: rowID, date: date)
        try database.execute(
            sqlWithoutEscaping: "UPDATE message SET is_read = ?, is_finished = 1 WHERE ROWID = ?",
            isRead ? 1 : 0,
            rowID
        )
        try insertChatJoin(messageRowID: rowID, messageDate: date)
        return date
    }

    func markRead(rowID: Int) throws {
        try database.execute(sqlWithoutEscaping: "UPDATE message SET is_read = 1 WHERE ROWID = ?", rowID)
    }

    /// A chat that was last read here at `start`, and a watcher that has seen it.
    func startWatching() throws -> EventWatcher {
        try database.execute(sqlWithoutEscaping: "UPDATE chat SET last_read_message_timestamp = ? WHERE ROWID = 1", start)
        _ = try receive(rowID: 1, isRead: true)
        let watcher = try EventWatcher(
            serverEventSender: { _ in },
            initialUpdatesCursor: MessageUpdatesCursor(lastRowID: 1, lastDateReadNanoseconds: 0, lastDateEditedNanoseconds: 0),
            currentUserID: "fixture-self@example.invalid",
            accountID: "default",
            db: imDatabase
        )
        _ = try watcher.diffChatStates()
        return watcher
    }
}

private func chatPatch(_ events: [ServerEvent]) throws -> JSONObject? {
    guard let event = events.first else { return nil }
    #expect(events.count == 1)
    return try #require((event.jsonObject()["entries"] as? [JSONObject])?.first)
}

@Test func readingElsewhereMovesTheLastReadTime() throws {
    let fixture = try ChatDatabaseFixture()
    defer { fixture.cleanup() }
    let watcher = try fixture.startWatching()

    let date = try fixture.receive(rowID: 2, isRead: false)
    #expect(try chatPatch(watcher.diffChatStates())?["isMarkedUnread"] as? Bool == true)

    try fixture.markRead(rowID: 2)
    let patch = try #require(try chatPatch(watcher.diffChatStates()))
    #expect(patch["isMarkedUnread"] as? Bool == false)
    #expect(patch["unreadCount"] as? Int == 0)
    #expect(try #require(patch["lastReadMessageSortKey"] as? Double) >= milliseconds(date))
}

@Test func messageThatArrivesReadIsReportedAsRead() throws {
    let fixture = try ChatDatabaseFixture()
    defer { fixture.cleanup() }
    let watcher = try fixture.startWatching()

    let date = try fixture.receive(rowID: 2, isRead: true)
    let patch = try #require(try chatPatch(watcher.diffChatStates()))
    #expect(patch["unreadCount"] as? Int == 0)
    #expect(try #require(patch["lastReadMessageSortKey"] as? Double) >= milliseconds(date))
}

@Test func newUnreadMessageKeepsTheLastReadTime() throws {
    let fixture = try ChatDatabaseFixture()
    defer { fixture.cleanup() }
    let watcher = try fixture.startWatching()

    let readDate = try fixture.receive(rowID: 2, isRead: true)
    _ = try watcher.diffChatStates()
    let unreadDate = try fixture.receive(rowID: 3, isRead: false)
    let patch = try #require(try chatPatch(watcher.diffChatStates()))
    let lastRead = try #require(patch["lastReadMessageSortKey"] as? Double)
    #expect(patch["isMarkedUnread"] as? Bool == true)
    #expect(patch["unreadCount"] == nil)
    #expect(lastRead >= milliseconds(readDate) && lastRead < milliseconds(unreadDate))
    // Nothing changed, so there's nothing more to send.
    #expect(try watcher.diffChatStates().isEmpty)
}

@Test func latestReadMessageDatesSkipUnreadMessages() throws {
    let fixture = try ChatDatabaseFixture()
    defer { fixture.cleanup() }

    let date = try fixture.receive(rowID: 1, isRead: true)
    _ = try fixture.receive(rowID: 2, isRead: false)
    #expect(try fixture.imDatabase.latestReadMessageDates(chatRowIDs: [1]) == [1: date])
}
