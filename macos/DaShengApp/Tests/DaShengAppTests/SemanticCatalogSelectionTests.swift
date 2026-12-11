import Foundation
import XCTest
@testable import DaShengApp

final class SemanticCatalogSelectionTests: XCTestCase {
    @MainActor
    private func makeFixture(_ result: String, delayed: Bool = false) throws -> (EngineClient, URL) {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: false)
        let defaults = try XCTUnwrap(UserDefaults(suiteName: root.lastPathComponent))
        let client = EngineClient(historyStore: HistoryStore(fileURL: root.appendingPathComponent("history.json"),
                                                            userDefaults: defaults))
        let script = #"""
            while IFS= read -r line; do
                case "$line" in
                    *discover_semantic_models*)
                        id=$(printf '%s' "$line" | /usr/bin/sed -n 's/.*"id":"\([^"]*\)".*/\1/p')
                        if [ "$3" = "late" ]; then
                            printf '%s\n' ready > "$4"
                            for i in $(/usr/bin/jot 200); do
                                [ -f "$5" ] && break
                                /bin/sleep 0.01
                            done
                        fi
                        printf '{"type":"semantic_catalog","id":"%s",%s}\n' "$id" "$1"
                        # This trailing marker makes the crossing of the actual client pipe observable.
                        printf '%s\n' '{"type":"assistant_reply","text":"catalog-fixture-replied"}';;
                    *configure_semantic*) printf '%s\n' unexpected > "$2";;
                    *shutdown*) exit;;
                esac
            done
            """#
        let launch = EngineLaunch(executable: URL(fileURLWithPath: "/bin/sh"),
            arguments: ["-c", script, "catalog-fixture", result, root.appendingPathComponent("enabled").path,
                        delayed ? "late" : "now", root.appendingPathComponent("ready").path,
                        root.appendingPathComponent("release").path],
            workingDirectory: root, resourceRoot: nil)
        client.start(launch: launch)
        client.engineReady = true
        return (client, root)
    }

    @MainActor
    private func awaitCatalog(_ client: EngineClient, status: String) async throws {
        for _ in 0..<200 where client.semanticStatus != status {
            try await Task.sleep(for: .milliseconds(10))
        }
        XCTAssertEqual(client.semanticStatus, status)
    }

    @MainActor
    func testChangingConnectionClearsOldCatalogAndItsSuccessNoticeWithoutEnabling() async throws {
        let (client, root) = try makeFixture(#""code":"listed","models":["example-chat","example-audio","other"]"#)
        defer {
            client.stop()
            try? FileManager.default.removeItem(at: root)
        }
        client.discoverSemantic(endpoint: "https://catalog.invalid/v1", key: "synthetic-key")
        try await awaitCatalog(client, status: "listed")
        let choice = try XCTUnwrap(client.semanticCatalogChoice)
        XCTAssertEqual(choice.models, ["example-chat", "example-audio", "other"])
        XCTAssertEqual(CloudModelCatalogList.matching(choice.models, search: "AUDIO"), ["example-audio"])
        XCTAssertEqual(CloudModelCatalogList.matching(choice.models, search: ""), choice.models)
        XCTAssertTrue(choice.accepts("example-audio", current: client.semanticCatalogChoice))
        XCTAssertFalse(choice.accepts("", current: client.semanticCatalogChoice))
        XCTAssertFalse(choice.accepts("not-listed", current: client.semanticCatalogChoice))
        XCTAssertFalse(client.semanticEnabled)
        client.invalidateSemanticCatalog()
        XCTAssertTrue(client.semanticModels.isEmpty)
        XCTAssertNil(client.semanticCatalogChoice)
        XCTAssertNil(client.semanticStatus, "Once the connection changes, the success prompt cannot describe an empty catalog.")
        XCTAssertFalse(choice.accepts("example-audio", current: client.semanticCatalogChoice))
        client.discoverSemantic(endpoint: "https://updated-catalog.invalid/v1", key: "synthetic-key")
        try await awaitCatalog(client, status: "listed")
        let next = try XCTUnwrap(client.semanticCatalogChoice)
        XCTAssertNotEqual(choice.id, next.id)
        XCTAssertEqual(choice.models, next.models)
        XCTAssertFalse(choice.accepts("example-audio", current: next))
        XCTAssertFalse(FileManager.default.fileExists(atPath: root.appendingPathComponent("enabled").path))
    }

    @MainActor
    func testEmptyOrFailedCatalogCannotPresentChooser() async throws {
        for (response, expected) in [
            (#""code":"listed","models":[]"#, "models_empty"),
            (#""code":"network","models":["not-a-success"]"#, "network"),
            (#""code":"timeout","models":[]"#, "timeout"),
            (#""code":"authentication","models":[]"#, "authentication"),
            (#""code":"catalog_unsupported","models":[]"#, "catalog_unsupported"),
            (#""code":"rate_limited","models":[]"#, "rate_limited"),
        ] {
            let (client, root) = try makeFixture(response)
            defer {
                client.stop()
                try? FileManager.default.removeItem(at: root)
            }
            client.discoverSemantic(endpoint: "https://catalog.invalid/v1", key: "synthetic-key")
            try await awaitCatalog(client, status: expected)
            XCTAssertNil(client.semanticCatalogChoice)
            XCTAssertTrue(client.semanticModels.isEmpty)
            XCTAssertFalse(client.semanticDiscovering)
            XCTAssertFalse(client.semanticEnabled)
            XCTAssertFalse(FileManager.default.fileExists(atPath: root.appendingPathComponent("enabled").path))
        }
    }

    @MainActor
    func testLateSuccessAfterConnectionEditCannotPresentChooser() async throws {
        let (client, root) = try makeFixture(#""code":"listed","models":["too-late"]"#, delayed: true)
        let release = root.appendingPathComponent("release")
        defer {
            try? Data().write(to: release)
            client.stop()
            try? FileManager.default.removeItem(at: root)
        }
        client.discoverSemantic(endpoint: "https://catalog.invalid/v1", key: "synthetic-key")
        let ready = root.appendingPathComponent("ready").path
        for _ in 0..<200 where !FileManager.default.fileExists(atPath: ready) {
            try await Task.sleep(for: .milliseconds(10))
        }
        XCTAssertTrue(FileManager.default.fileExists(atPath: ready))
        XCTAssertTrue(client.semanticDiscovering)
        client.invalidateSemanticCatalog()
        try Data().write(to: release)
        for _ in 0..<200 where client.reply != "catalog-fixture-replied" {
            try await Task.sleep(for: .milliseconds(10))
        }
        XCTAssertEqual(client.reply, "catalog-fixture-replied")
        XCTAssertNil(client.semanticCatalogChoice)
        XCTAssertNil(client.semanticStatus)
        XCTAssertFalse(client.semanticDiscovering)
    }
}
