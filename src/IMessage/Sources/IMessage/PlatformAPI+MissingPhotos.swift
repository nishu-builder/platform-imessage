import Foundation
import IMDatabase
import IMessageCore
import Logging
import PlatformSDK

private let missingPhotosLog = Logger(imessageLabel: "missing-photos")

/// Photos Messages no longer keeps on this Mac, because they're only in iCloud.
enum MissingPhotos {
    /// How many of the chat's latest messages to look through.
    static let messageWindow = 50
    /// How many photos to fetch each time a chat is opened.
    static let fetchLimit = 5
    /// Lets someone click through chats without fetching from each one.
    static let selectionDelay: TimeInterval = 1.5
    /// Messages fetches new photos by itself, so leave those alone.
    static let minimumAge: TimeInterval = 2 * 60

    /// The newest messages with a photo that isn't on this Mac, newest first.
    static func messageIDs(in messages: [PlatformSDK.Message], excluding skipped: Set<String> = [], now: Date = Date()) -> [String] {
        let latestTimestamp = (now.timeIntervalSince1970 - minimumAge) * 1000
        return messages
            .filter { message in
                Double(message.timestamp) <= latestTimestamp && !skipped.contains(message.id) && hasMissingPhoto(message)
            }
            .sorted { $0.timestamp > $1.timestamp }
            .prefix(fetchLimit)
            .map(\.id)
    }

    static func hasMissingPhoto(_ message: PlatformSDK.Message) -> Bool {
        message.attachments?.contains { $0.type == .img && $0.loading == true && $0.isSticker != true } == true
    }
}

extension PlatformAPI {
    /// Fetches the latest missing photos in a chat, one at a time, for as long as it stays selected.
    func loadMissingPhotos(
        threadID: String,
        publicThreadID: String,
        isStillSelected: @escaping @Sendable () -> Bool
    ) async throws {
        try await Task.sleep(forTimeInterval: MissingPhotos.selectionDelay)
        guard isStillSelected() else { return }

        let messages = try await runDBQuery { db, currentUser, accountID in
            try Self.getMessages(
                db: db,
                threadID: publicThreadID,
                pagination: nil,
                currentUserID: currentUser.id,
                accountID: accountID,
                limit: MissingPhotos.messageWindow
            ).items
        }

        for messageID in MissingPhotos.messageIDs(in: messages, excluding: unavailablePhotoMessageIDs.read()) {
            guard isStillSelected() else { return }
            // If the chat can't be verified, this throws and the next selection tries again.
            // Without Contacts access that's usually the case from the second photo on: the chat is
            // already open, and the reply transcript covers the one `openAndWaitForSelection` reads.
            let pressed = try await withMessagesController { controller in
                // Opening an unread chat in Messages could mark it read.
                guard isStillSelected(), controller.canWorkInBackground,
                      try controller.db.isThreadRead(chatGUID: threadID),
                      // Pressing a photo that's already here would open it instead.
                      let message = try await self.getMessage(threadID: publicThreadID, messageID: messageID),
                      MissingPhotos.hasMissingPhoto(message) else { return false }
                try await controller.loadAttachment(threadID: threadID, messageID: messageID)
                return true
            }
            guard pressed else { return }
            do {
                try await sendLoadedAttachment(threadID: publicThreadID, messageID: messageID)
                missingPhotosLog.debug("fetched a photo in \(publicThreadID)")
            } catch let error as CancellationError {
                throw error
            } catch {
                // It may be gone from iCloud. Don't try it again until the next launch.
                missingPhotosLog.error("a photo didn't arrive in \(publicThreadID): \(error)")
                unavailablePhotoMessageIDs.withLock { _ = $0.insert(messageID) }
                return
            }
        }
    }
}
