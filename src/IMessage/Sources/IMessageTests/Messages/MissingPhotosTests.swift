import Foundation
@testable import IMessage
import PlatformSDK
import Testing

private let now = Date(timeIntervalSince1970: 1_800_000_000)

private func message(
    _ id: String,
    minutesAgo: Double,
    type: PlatformSDK.AttachmentType = .img,
    loading: Bool = true,
    isSticker: Bool? = nil
) -> PlatformSDK.Message {
    PlatformSDK.Message(
        id: id,
        timestamp: .init((now.timeIntervalSince1970 - minutesAgo * 60) * 1000),
        senderID: "sender",
        attachments: [PlatformSDK.Attachment(id: "\(id)-file", type: type, loading: loading, isSticker: isSticker)]
    )
}

@Test private func missingPhotosAreFetchedNewestFirstUpToTheLimit() {
    let messages = (1...8).map { message("m\($0)", minutesAgo: Double($0) * 10) }
    #expect(MissingPhotos.messageIDs(in: messages.reversed(), limit: 5, now: now) == ["m1", "m2", "m3", "m4", "m5"])
}

@Test private func onlyMissingPhotosAreFetched() {
    let messages = [
        message("here", minutesAgo: 10, loading: false),
        message("video", minutesAgo: 10, type: .video),
        message("sticker", minutesAgo: 10, isSticker: true),
        message("arriving", minutesAgo: 1),
        message("failed-before", minutesAgo: 10),
        message("missing", minutesAgo: 10),
    ]
    #expect(MissingPhotos.messageIDs(in: messages, excluding: ["failed-before"], now: now) == ["missing"])
}

/// `#expect` can't call mutating methods on a value.
private final class TestQueue {
    private var queue = MissingPhotos.Queue()
    func select(_ publicThreadID: String?, id: UUID) { queue.select(publicThreadID, id: id) }
    func selectionID(for publicThreadID: String) -> UUID? { queue.selectionID(for: publicThreadID) }
    func add(_ added: [String], selectionID: UUID) -> Bool { queue.add(added, selectionID: selectionID) }
    func next(selectionID: UUID) -> String? { queue.next(selectionID: selectionID) }
    func stop(selectionID: UUID) { queue.stop(selectionID: selectionID) }
}

@Test private func photosScrolledToLastAreFetchedFirst() {
    let queue = TestQueue()
    let selection = UUID()
    queue.select("chat", id: selection)
    #expect(queue.selectionID(for: "chat") == selection)
    #expect(queue.selectionID(for: "other") == nil)

    #expect(queue.add(["a", "b"], selectionID: selection))
    #expect(queue.next(selectionID: selection) == "a")
    // A fetch is already running, so it picks these up.
    #expect(!queue.add(["c", "d"], selectionID: selection))
    #expect(["c", "d", "b"].allSatisfy { queue.next(selectionID: selection) == $0 })
    #expect(queue.next(selectionID: selection) == nil)
    #expect(queue.add(["e"], selectionID: selection))
}

@Test private func aLongScrollKeepsOnlyTheLatestPhotos() {
    let queue = TestQueue()
    let selection = UUID()
    queue.select("chat", id: selection)
    _ = queue.add((1...8).map { "old\($0)" }, selectionID: selection)
    _ = queue.add((1...8).map { "new\($0)" }, selectionID: selection)
    var fetched: [String] = []
    while let id = queue.next(selectionID: selection) { fetched.append(id) }
    #expect(fetched == (1...8).map { "new\($0)" } + ["old1", "old2"])
}

@Test private func leavingAChatStopsFetching() {
    let queue = TestQueue()
    let (first, second) = (UUID(), UUID())
    queue.select("chat", id: first)
    #expect(queue.add(["a", "b"], selectionID: first))
    queue.select("chat", id: second)
    #expect(queue.next(selectionID: first) == nil)
    #expect(!queue.add(["c"], selectionID: first))
    // The first fetch winding down doesn't affect the second.
    #expect(queue.add(["d", "e"], selectionID: second))
    queue.stop(selectionID: first)
    #expect(queue.next(selectionID: second) == "d")
    queue.stop(selectionID: second)
    #expect(queue.next(selectionID: second) == nil)
    #expect(queue.add(["f"], selectionID: second))
}
