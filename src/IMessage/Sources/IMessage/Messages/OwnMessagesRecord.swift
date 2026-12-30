import AppKit
import Darwin
import IMessageCore
import Logging

private let log = Logger(imessageLabel: "own-messages-record")

/// Remembers a Messages process that we launched, so that a later run can close it if this one crashes.
///
/// The record is a file that stays locked for as long as its owner is alive. A Messages is a leftover
/// only if its record is unlocked and names that exact process.
final class OwnMessagesRecord {
    private static let prefix = "own-messages-"
    private let lock: WindowCoordinationFileLock

    init(pid: pid_t) throws {
        guard let startTime = Self.startTime(of: pid) else { throw ErrorMessage("Messages exited before it was recorded") }
        lock = try WindowCoordinationFileLock(name: Self.prefix + "\(pid)", wait: false)
        try lock.write(startTime)
    }

    /// Call when the process no longer belongs to us, so that nobody closes it.
    func forget() {
        do { try lock.write("") } catch { log.error("couldn't forget our Messages: \(error)") }
    }

    static func closeLeftovers() {
        let leftovers = WindowCoordinationFileLock.names(withPrefix: prefix).compactMap { name -> NSRunningApplication? in
            guard let pid = pid_t(name.dropFirst(prefix.count)), let app = leftover(pid: pid, name: name) else { return nil }
            guard !isInUse(app) else {
                log.notice("leaving a leftover Messages open because it's being used")
                return nil
            }
            log.notice("closing a leftover Messages")
            app.terminate()
            return app
        }
        let deadline = Date().addingTimeInterval(2)
        while leftovers.contains(where: { MessagesInstanceTarget.isRunning(pid: $0.processIdentifier) }), Date() < deadline {
            Thread.sleep(forTimeInterval: 0.02)
        }
    }

    private static func leftover(pid: pid_t, name: String) -> NSRunningApplication? {
        // Locking fails while the owner is alive.
        guard let recorded = try? WindowCoordinationFileLock(name: name, wait: false).read(),
              names(recorded, processStartedAt: startTime(of: pid)),
              let app = NSRunningApplication(processIdentifier: pid), app.bundleIdentifier == messagesBundleID
        else { return nil }
        return app
    }

    /// The system reuses process IDs, so the start time has to match too.
    static func names(_ recorded: String, processStartedAt startTime: String?) -> Bool {
        !recorded.isEmpty && recorded == startTime
    }

    private static func isInUse(_ app: NSRunningApplication) -> Bool {
        let windows = CGWindowListCopyWindowInfo(.optionOnScreenOnly, kCGNullWindowID) as? [[CFString: Any]]
        guard let windows else { return true }
        return MessagesInstanceTarget.isActive(app) || windows.contains {
            $0[kCGWindowOwnerPID] as? pid_t == app.processIdentifier && $0[kCGWindowLayer] as? Int == 0
        }
    }

    static func startTime(of pid: pid_t) -> String? {
        var info = proc_bsdinfo()
        let size = Int32(MemoryLayout<proc_bsdinfo>.stride)
        guard proc_pidinfo(pid, PROC_PIDTBSDINFO, 0, &info, size) == size else { return nil }
        return "\(info.pbi_start_tvsec).\(info.pbi_start_tvusec)"
    }
}
