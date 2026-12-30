import Foundation
import IMDatabase
import IMessageCore
import Logging
import PlatformSDK

private let missingPhotosLog = Logger(imessageLabel: "missing-photos")

/// Photos Messages no longer keeps on this Mac, because they're only in iCloud.
enum MissingPhotos {
    /// How many of the chat's latest messages to look through when it's opened.
    static let messageWindow = 50
    /// How many of those photos to fetch.
    static let fetchLimit = 5
    /// Lets someone click through chats without fetching from each one.
    static let selectionDelay: TimeInterval = 1.5
    /// Messages fetches new photos by itself, so leave those alone.
    static let minimumAge: TimeInterval = 2 * 60

    /// The newest messages with a photo that isn't on this Mac, newest first.
    static func messageIDs(
        in messages: [PlatformSDK.Message],
        excluding skipped: Set<String> = [],
        limit: Int = .max,
        now: Date = Date()
    ) -> [String] {
        let latestTimestamp = (now.timeIntervalSince1970 - minimumAge) * 1000
        return messages
            .filter { message in
                Double(message.timestamp) <= latestTimestamp && !skipped.contains(message.id) && hasMissingPhoto(message)
            }
            .sorted { $0.timestamp > $1.timestamp }
            .prefix(limit)
            .map(\.id)
    }

    static func hasMissingPhoto(_ message: PlatformSDK.Message) -> Bool {
        message.attachments?.contains { $0.type == .img && $0.loading == true && $0.isSticker != true } == true
    }

    /// Photos waiting to be fetched in the selected chat.
    struct Queue {
        /// Scrolling a long way shouldn't keep Messages busy with photos that are no longer in view.
        static let capacity = 10

        private var selection: (id: UUID, publicThreadID: String)?
        private var messageIDs: [String] = []
        private var isFetching = false

        mutating func select(_ publicThreadID: String?, id: UUID) {
            self = Queue()
            selection = publicThreadID.map { (id, $0) }
        }

        func selectionID(for publicThreadID: String) -> UUID? {
            selection?.publicThreadID == publicThreadID ? selection?.id : nil
        }

        /// Puts photos ahead of the ones already waiting. Returns whether the caller should start fetching.
        mutating func add(_ added: [String], selectionID: UUID) -> Bool {
            guard selection?.id == selectionID, !added.isEmpty else { return false }
            messageIDs = Array((added + messageIDs.filter { !added.contains($0) }).prefix(Self.capacity))
            defer { isFetching = true }
            return !isFetching
        }

        mutating func next(selectionID: UUID) -> String? {
            guard selection?.id == selectionID else { return nil }
            guard !messageIDs.isEmpty else {
                isFetching = false
                return nil
            }
            return messageIDs.removeFirst()
        }

        /// Gives up on what's waiting, until more is added.
        mutating func stop(selectionID: UUID) {
            guard selection?.id == selectionID else { return }
            messageIDs = []
            isFetching = false
        }
    }
}

extension PlatformAPI {
    /// Fetches the latest missing photos in a chat that was just opened.
    func fetchLatestMissingPhotos(publicThreadID: String, selectionID: UUID) {
        guard Defaults.loadMissingPhotos else { return }
        fetchMissingPhotos(publicThreadID: publicThreadID, selectionID: selectionID) { [self] in
            // Lets someone click through chats without reading each one.
            try await Task.sleep(forTimeInterval: MissingPhotos.selectionDelay)
            guard missingPhotos.read().selectionID(for: publicThreadID) == selectionID else { return [] }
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
            return MissingPhotos.messageIDs(in: messages, excluding: unavailablePhotoMessageIDs.read(), limit: MissingPhotos.fetchLimit)
        }
    }

    /// Fetches the missing photos in messages that someone scrolled to.
    func fetchMissingPhotos(in messages: [PlatformSDK.Message], publicThreadID: String) {
        guard Defaults.loadMissingPhotos, let selectionID = missingPhotos.read().selectionID(for: publicThreadID) else { return }
        let messageIDs = MissingPhotos.messageIDs(in: messages, excluding: unavailablePhotoMessageIDs.read())
        guard !messageIDs.isEmpty else { return }
        fetchMissingPhotos(publicThreadID: publicThreadID, selectionID: selectionID) { messageIDs }
    }

    private func fetchMissingPhotos(
        publicThreadID: String,
        selectionID: UUID,
        find: @escaping @Sendable () async throws -> [String]
    ) {
        MessagesControllerAutomationLane.escapingTask { [weak self] in
            do {
                let found = try await find()
                guard let self, missingPhotos.withLock({ $0.add(found, selectionID: selectionID) }) else { return }
                let threadID = try originalThreadID(for: publicThreadID)
                while let messageID = missingPhotos.withLock({ $0.next(selectionID: selectionID) }) {
                    guard try await fetchMissingPhoto(messageID, threadID: threadID, publicThreadID: publicThreadID, selectionID: selectionID) else {
                        missingPhotos.withLock { $0.stop(selectionID: selectionID) }
                        return
                    }
                }
            } catch {
                // If the chat can't be verified, scrolling or opening it again tries again.
                self?.missingPhotos.withLock { $0.stop(selectionID: selectionID) }
                missingPhotosLog.error("failed to look for missing photos: \(error)")
            }
        }
    }

    /// Returns whether to carry on with the next photo.
    private func fetchMissingPhoto(_ messageID: String, threadID: String, publicThreadID: String, selectionID: UUID) async throws -> Bool {
        enum Outcome { case pressed, alreadyHere, stop }
        let outcome = try await withMessagesController { [self] controller -> Outcome in
            // Opening an unread chat in Messages could mark it read.
            guard missingPhotos.read().selectionID(for: publicThreadID) == selectionID, controller.canWorkInBackground,
                  try controller.db.isThreadRead(chatGUID: threadID) else { return .stop }
            // Pressing a photo that's already here would open it instead.
            guard let message = try await getMessage(threadID: publicThreadID, messageID: messageID),
                  MissingPhotos.hasMissingPhoto(message) else { return .alreadyHere }
            try await controller.loadAttachment(threadID: threadID, messageID: messageID)
            return .pressed
        }
        guard outcome == .pressed else { return outcome == .alreadyHere }
        do {
            try await sendLoadedAttachment(threadID: publicThreadID, messageID: messageID)
            missingPhotosLog.info("fetched a photo")
            return true
        } catch let error as CancellationError {
            throw error
        } catch {
            // It may be gone from iCloud, so don't try it again until the next launch. If the network is
            // down the rest would fail too, so leave them for later.
            missingPhotosLog.error("a photo didn't arrive: \(error)")
            unavailablePhotoMessageIDs.withLock { _ = $0.insert(messageID) }
            return false
        }
    }
}
