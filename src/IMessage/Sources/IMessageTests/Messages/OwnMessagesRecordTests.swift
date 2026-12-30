import Darwin
import Foundation
import Testing
@testable import IMessage

@Test
func ownMessagesRecordNamesOneExactProcess() throws {
    let startTime = try #require(OwnMessagesRecord.startTime(of: getpid()))
    #expect(OwnMessagesRecord.names(startTime, processStartedAt: startTime))
    #expect(!OwnMessagesRecord.names("1.0", processStartedAt: startTime))
    // A forgotten record, or a process that has exited, never names anything.
    #expect(!OwnMessagesRecord.names("", processStartedAt: startTime))
    #expect(!OwnMessagesRecord.names("", processStartedAt: nil))
    #expect(!OwnMessagesRecord.names(startTime, processStartedAt: nil))
}

@Test
func windowCoordinationFileLockKeepsItsContentsAfterRelease() throws {
    let name = "test-contents-\(UUID().uuidString)"
    var first: WindowCoordinationFileLock? = try WindowCoordinationFileLock(name: name, wait: false)
    try first?.write("a longer value")
    try first?.write("value")
    first = nil
    let second = try WindowCoordinationFileLock(name: name, wait: false)
    #expect(try second.read() == "value")
    #expect(WindowCoordinationFileLock.names(withPrefix: name) == [name])
    try second.write("")
    #expect(try second.read() == "")
}
