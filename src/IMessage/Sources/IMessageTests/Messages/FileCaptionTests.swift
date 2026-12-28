@testable import IMessage
import Testing

private let file = "\u{FFFC}"

@Test(arguments: [
    ("\(file)\nlook at this", "look at this"),
    ("\(file)look at this", "look at this"),
    ("\(file)\nfirst\nsecond 🎉", "first\nsecond 🎉"),
    ("\(file)\nlook", "  look\n"),
    // Messages replaces a typed mention with the contact's name, without the "@".
    ("\(file)\nthanks Sam", "thanks @Sam"),
])
private func fieldWithFileAndCaptionIsReadyToSend(value: String, caption: String) {
    #expect(fieldHoldsFileAndCaption(value, caption: caption))
}

@Test(arguments: [
    ("", "look at this"),
    ("\(file)\n", "look at this"), // the caption hasn't landed
    ("look at this", "look at this"), // the file is gone
    ("\(file)\nlook", "look at this"), // only part of the caption landed
    ("look at this\(file)", "look at this"), // the caption is ahead of the file
])
private func fieldMissingFileOrCaptionIsNotReadyToSend(value: String, caption: String) {
    #expect(!fieldHoldsFileAndCaption(value, caption: caption))
}
