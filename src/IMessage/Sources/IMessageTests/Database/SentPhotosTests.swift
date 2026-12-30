import Foundation
@testable import IMDatabase
@testable import IMessage
import Testing

@Test func attachmentCountIsForOneMessage() throws {
    let fixture = try ChatDatabaseFixture()
    defer { fixture.cleanup() }
    for rowID in 1 ... 3 { try fixture.insertMessage(rowID: rowID) }
    for (rowID, messageRowID) in [(1, 1), (2, 2), (3, 2), (4, 2)] {
        try fixture.insertAttachment(rowID: rowID, messageRowID: messageRowID, filename: "/photo-\(rowID).png", transferState: 5)
    }

    #expect(try (1 ... 3).map { try fixture.imDatabase.attachmentCount(messageRowID: $0) } == [1, 3, 0])
}

@Test(arguments: [
    ("any;-;+15555550100", "iMessage", true),
    ("any;-;+15555550100", "SMS", false),
    ("any;-;+15555550100", "RCS", false),
    ("iMessage;-;+15555550100", "iMessage", true),
    ("SMS;-;+15555550100", "iMessage", false),
])
private func photosGoTogetherOnlyInIMessageChats(chatGUID: String, service: String, expected: Bool) throws {
    let fixture = try ChatDatabaseFixture(chatGUID: chatGUID)
    defer { fixture.cleanup() }
    try fixture.insertMessage(rowID: 1, service: "iMessage")
    try fixture.insertMessage(rowID: 2, service: service)
    try fixture.insertChatJoin(messageRowID: 1, messageDate: 1)
    try fixture.insertChatJoin(messageRowID: 2, messageDate: 2)

    #expect(try PlatformAPI.isIMessageChat(db: fixture.imDatabase, threadID: chatGUID) == expected)
    #expect(try !PlatformAPI.isIMessageChat(db: fixture.imDatabase, threadID: "any;-;+15555550199"))
}
