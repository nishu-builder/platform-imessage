@testable import IMessage
import Testing

private let photo = MessageCellMatcher(kind: .attachment, text: nil, linkHost: nil, isFromMe: true)
private func text(_ text: String) -> MessageCellMatcher {
    MessageCellMatcher(kind: .text, text: text, linkHost: nil, isFromMe: true)
}

private func match(_ rows: [TranscriptRow], _ bubbles: [MessageCellMatcher]) -> [MessageCellMatcher]? {
    matchTranscriptRows(rows, bubbleCount: bubbles.count) { bubbles[$0] == $1 }
}

private let threePhotosAndText = [
    TranscriptRow(matcher: text("before")),
    TranscriptRow(matcher: photo, maxBubbles: 3),
    TranscriptRow(matcher: text("caption")),
]

@Test(arguments: [
    [text("before"), photo, photo, photo, text("caption")], // separate bubbles
    [text("before"), photo, text("caption")], // one stack
    [photo, photo, text("caption")], // the first photo is above the bubbles that were read
])
func photosSentTogetherMatchHoweverTheyAreShown(bubbles: [MessageCellMatcher]) {
    #expect(match(threePhotosAndText, bubbles) == bubbles)
}

@Test(arguments: [
    [text("before"), photo, photo, photo, photo, text("caption")], // a photo too many
    [text("before"), text("caption")], // no photos
    [text("another chat"), photo, photo, photo, text("caption")],
    [text("before"), photo, photo, photo, text("another chat")],
    [],
])
func otherBubblesDontMatchPhotosSentTogether(bubbles: [MessageCellMatcher]) {
    #expect(match(threePhotosAndText, bubbles) == nil)
}

@Test func separatePhotoMessagesEachNeedABubble() {
    let rows = [
        TranscriptRow(matcher: photo),
        TranscriptRow(matcher: photo, maxBubbles: 2),
        TranscriptRow(matcher: text("end")),
    ]
    #expect(match([rows[0], rows[2]], [photo, photo, text("end")]) == nil)
    #expect(match(rows, [photo, photo, photo, text("end")]) != nil)
    #expect(match(rows, [photo, photo, photo, photo, text("end")]) == nil)
}
