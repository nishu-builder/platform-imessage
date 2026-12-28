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
    #expect(MissingPhotos.messageIDs(in: messages.reversed(), now: now) == ["m1", "m2", "m3", "m4", "m5"])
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
