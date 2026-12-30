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

@Test(arguments: [
    ("\(file)\n\(file)\n", 2, nil),
    ("\(file)\(file)\(file)", 3, nil),
    ("\(file)\n\(file)\nlook at these", 2, "look at these"),
    ("\(file)\(file)first\nsecond 🎉", 2, "first\nsecond 🎉"),
    ("\(file)\n\(file)\nthanks Sam", 2, "thanks @Sam"),
    ("\(file)\(file)odd \(file) text", 2, "odd \(file) text"),
] as [(String, Int, String?)])
private func fieldWithEveryPhotoIsReadyToSend(value: String, count: Int, caption: String?) {
    #expect(fieldHoldsFiles(value, count: count, caption: caption))
}

@Test(arguments: [
    ("", 2, nil),
    ("\(file)\n", 2, nil), // the second photo hasn't landed
    ("\(file)\n\(file)\n\(file)\n", 2, nil), // one landed twice
    ("\(file)\nleftover\(file)", 2, nil), // there was text between them
    ("\(file)\(file)leftover", 2, nil),
    ("\(file)\(file)", 2, "look at these"), // the caption hasn't landed
    ("\(file)look at these\(file)", 2, "look at these"), // the caption isn't last
    ("\(file)\nlook at these", 2, "look at these"), // a photo is gone
    ("\(file)\(file)look", 2, "look at these"), // only part of the caption landed
] as [(String, Int, String?)])
private func fieldMissingPhotosOrCaptionIsNotReadyToSend(value: String, count: Int, caption: String?) {
    #expect(!fieldHoldsFiles(value, count: count, caption: caption))
}
