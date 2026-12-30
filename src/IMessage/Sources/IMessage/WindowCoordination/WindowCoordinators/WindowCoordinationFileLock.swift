import Darwin
import Foundation

/// A per-user lock shared by independent hosts. Keep its inode after release so
/// existing waiters and later openers always coordinate through the same file.
final class WindowCoordinationFileLock {
    private static let directory = "/private/tmp"
    private static let filePrefix = "beeper-imessage-"
    private static var fileSuffix: String { "-\(getuid()).lock" }
    private let descriptor: Int32

    init(name: String, wait: Bool = true) throws {
        guard !name.isEmpty, name.utf8.allSatisfy({
            (48...57).contains($0) || (65...90).contains($0) || (97...122).contains($0) || $0 == 45 || $0 == 95
        }) else {
            throw NSError(domain: NSPOSIXErrorDomain, code: Int(EINVAL))
        }
        let path = "\(Self.directory)/\(Self.filePrefix)\(name)\(Self.fileSuffix)"
        let descriptor = open(path, O_CREAT | O_RDWR | O_NOFOLLOW | O_CLOEXEC, S_IRUSR | S_IWUSR)
        guard descriptor >= 0 else { throw Self.posixError() }
        do {
            var info = stat()
            guard fstat(descriptor, &info) == 0 else { throw Self.posixError() }
            guard info.st_uid == getuid(), info.st_mode & S_IFMT == S_IFREG else {
                throw NSError(domain: NSPOSIXErrorDomain, code: Int(EINVAL))
            }
            let operation = wait ? LOCK_EX : LOCK_EX | LOCK_NB
            while flock(descriptor, operation) != 0 {
                if errno == EINTR { continue }
                if !wait && errno == EWOULDBLOCK { throw WindowCoordinatorError.instanceInUse }
                throw Self.posixError()
            }
        } catch {
            close(descriptor)
            throw error
        }
        self.descriptor = descriptor
    }

    static func names(withPrefix prefix: String) -> [String] {
        ((try? FileManager.default.contentsOfDirectory(atPath: directory)) ?? [])
            .filter { $0.hasPrefix(filePrefix + prefix) && $0.hasSuffix(fileSuffix) }
            .map { String($0.dropFirst(filePrefix.count).dropLast(fileSuffix.count)) }
    }

    func read() throws -> String {
        var buffer = [UInt8](repeating: 0, count: 256)
        let count = pread(descriptor, &buffer, buffer.count, 0)
        guard count >= 0 else { throw Self.posixError() }
        return String(decoding: buffer.prefix(count), as: UTF8.self)
    }

    func write(_ contents: String) throws {
        let bytes = Array(contents.utf8)
        guard ftruncate(descriptor, 0) == 0, pwrite(descriptor, bytes, bytes.count, 0) == bytes.count else { throw Self.posixError() }
    }

    deinit {
        while flock(descriptor, LOCK_UN) != 0 && errno == EINTR {}
        close(descriptor)
    }

    private static func posixError() -> NSError {
        NSError(domain: NSPOSIXErrorDomain, code: Int(errno))
    }
}
