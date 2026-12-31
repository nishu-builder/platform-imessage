import Foundation
import IMessageCore

public struct ChatState: Equatable {
    public var isUnread: Bool
    /// The later of the chat's own last-read time and the date of its newest
    /// incoming message, if that one is read. Reading on another device marks
    /// the messages as read, but often leaves the chat's time as it was.
    public var lastReadMessageTimestamp: Date

    public init(isUnread: Bool, lastReadMessageTimestamp: Date) {
        self.isUnread = isUnread
        self.lastReadMessageTimestamp = lastReadMessageTimestamp
    }
}

extension ChatState: CustomStringConvertible {
    public var description: String {
        let unreadDescription = isUnread ? "unread" : "read"
        return "[\(unreadDescription), last read: \(lastReadMessageTimestamp)]"
    }
}

public extension IMDatabase {
    func isThreadRead(chatGUID: String) throws -> Bool {
        let chat = try chat(withGUID: chatGUID).orThrow(ErrorMessage("expected chat \(chatGUID) to exist"))
        let statement = try cachedStatement(forEscapedSQL: threadUnreadQuery).reset()
        try statement.bind(chat.id)
        let isUnread = try statement.mapRowsUntilDone { row in
            try row[0].expectConverting(Int.self) != 0
        }.first ?? false
        return !isUnread
    }

    func chatStates() throws -> [String: ChatState] {
        let statement = try cachedStatement(forEscapedSQL: unreadStatesQuery).reset()

        var chatStates: [String: ChatState] = [:]

        try statement.stepUntilDone { row in
            let chatGUID = try row[0].expect(String.self)

            let lastReadMessageTimestamp = try Date(nanosecondsSinceReferenceDate: row[2].expect(Int.self))

            let isUnread = try row[1].expectConverting(Int.self) != 0

            chatStates[chatGUID] = ChatState(isUnread: isUnread, lastReadMessageTimestamp: lastReadMessageTimestamp)
        }

        return chatStates
    }
}

private let unreadStatesQuery = """
    SELECT
        c.guid AS chat_guid,
        COALESCE(latest.is_read = 0, 0) AS is_unread,
        MAX(c.last_read_message_timestamp, CASE WHEN latest.is_read = 1 THEN latest.date ELSE 0 END) AS last_read
    FROM
        chat c
        LEFT JOIN message latest ON latest.ROWID = (
            SELECT cm.message_id
            FROM chat_message_join cm
            INNER JOIN message m ON m.ROWID = cm.message_id
            WHERE cm.chat_id = c.ROWID
              AND \(unreadCandidatePredicateSQL)
            ORDER BY cm.message_date DESC, cm.message_id DESC
            LIMIT 1
        )
    WHERE EXISTS (
        SELECT 1
        FROM chat_message_join cm
        WHERE cm.chat_id = c.ROWID
    )
    """

private let threadUnreadQuery = """
    SELECT
        COALESCE((
            SELECT m.is_read = 0
            FROM chat_message_join cm
            INNER JOIN message m ON m.ROWID = cm.message_id
            WHERE cm.chat_id = ?
              AND \(unreadCandidatePredicateSQL)
            ORDER BY cm.message_date DESC, cm.message_id DESC
            LIMIT 1
        ), 0) AS is_unread
    """
