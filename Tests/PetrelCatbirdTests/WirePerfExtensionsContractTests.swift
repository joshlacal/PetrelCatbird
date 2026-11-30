import Foundation
import Petrel
import PetrelCatbird
import XCTest

final class WirePerfExtensionsContractTests: XCTestCase {
    private static let convId = "10112233-4455-4677-8899-aabbccddeeff"
    private static let entryId = "00112233-4455-4677-8899-aabbccddeeff"
    private static let devId = "20112233-4455-4677-8899-aabbccddeeff"
    private static let bytes32 = Data(repeating: 0x22, count: 32).base64EncodedString()
    private static let bytes64 = Data(repeating: 0x33, count: 64).base64EncodedString()

    func testMessageAvailableEventBackwardAndInlineEntryRoundTrip() throws {
        let legacyRaw = Data(#"{"conversationId":"\#(Self.convId)","seq":9}"#.utf8)
        let legacy = try JSONDecoder().decode(BlueCatbirdChatDefs.MessageAvailableEvent.self, from: legacyRaw)
        XCTAssertEqual(legacy.conversationId, Self.convId)
        XCTAssertEqual(legacy.seq, 9)
        XCTAssertNil(legacy.entry)
        XCTAssertNil(legacy.sequencerReceipt)
        XCTAssertTrue(legacy.extraFields.isEmpty)

        let richObj: [String: Any] = [
            "conversationId": Self.convId,
            "seq": 9,
            "entry": [
                "entryId": Self.entryId,
                "conversationId": Self.convId,
                "seq": 9,
                "payloadPruned": true,
                "receivedAt": "2026-11-30T12:00:00.000Z",
            ],
            "sequencerReceipt": [
                "conversationId": Self.convId,
                "generation": 0,
                "groupId": ["$bytes": Self.bytes32],
                "epoch": 3,
                "entryId": Self.entryId,
                "seq": 9,
                "senderDid": "did:plc:abcdefghijklmnopqrstuvwx",
                "senderDeviceId": Self.devId,
                "archiveCommitment": ["$bytes": Self.bytes32],
                "issuedAtMs": 1_764_504_000_000,
                "sequencerDid": "did:web:mlschat.catbird.blue",
                "kid": "did:web:mlschat.catbird.blue#mls-receipt-1",
                "signature": ["$bytes": Self.bytes64],
            ],
        ]
        let richData = try JSONSerialization.data(withJSONObject: richObj, options: [.sortedKeys])
        let rich = try JSONDecoder().decode(BlueCatbirdChatDefs.MessageAvailableEvent.self, from: richData)
        XCTAssertEqual(rich.entry?.entryId, Self.entryId)
        XCTAssertEqual(rich.entry?.payloadPruned, true)
        XCTAssertEqual(rich.sequencerReceipt?.seq, 9)
        XCTAssertTrue(rich.extraFields.isEmpty)

        let roundTrip = try JSONDecoder().decode(
            BlueCatbirdChatDefs.MessageAvailableEvent.self,
            from: JSONEncoder().encode(rich)
        )
        XCTAssertEqual(roundTrip, rich)
    }

    func testGetEntriesParametersAndInlineStateDecode() throws {
        let params = BlueCatbirdChatGetEntries.Parameters(
            actorDeviceId: Self.devId,
            conversationId: Self.convId,
            afterSeq: 5,
            limit: 50,
            includeState: true,
            deletionsAfter: 0
        )
        XCTAssertEqual(params.includeState, true)
        XCTAssertEqual(params.deletionsAfter, 0)

        let legacyOut = try JSONDecoder().decode(
            BlueCatbirdChatGetEntries.Output.self,
            from: Data(#"{"entries":[],"nextAfterSeq":5,"hasMore":false}"#.utf8)
        )
        XCTAssertNil(legacyOut.conversationState)
    }

    func testPiggybackedAckAndSendMessageOutputRoundTrip() throws {
        let ackObj: [String: Any] = [
            "conversationId": Self.convId,
            "generation": 0,
            "actorDeviceId": Self.devId,
            "keyId": String(repeating: "A", count: 43),
            "authGeneration": 1,
            "upToSeq": 14,
            "signedAt": "2026-11-30T12:00:00.000Z",
            "signature": ["$bytes": Self.bytes64],
        ]
        let ackData = try JSONSerialization.data(withJSONObject: ackObj, options: [.sortedKeys])
        let ack = try JSONDecoder().decode(BlueCatbirdChatDefs.PiggybackedEntryAck.self, from: ackData)
        XCTAssertEqual(ack.upToSeq, 14)
        XCTAssertTrue(ack.extraFields.isEmpty)

        let outObj: [String: Any] = [
            "entry": [
                "entryId": Self.entryId,
                "conversationId": Self.convId,
                "seq": 15,
                "payloadPruned": true,
                "receivedAt": "2026-11-30T12:00:01.000Z",
            ],
            "acknowledgedSeq": 14,
            "prunedCount": 2,
        ]
        let outData = try JSONSerialization.data(withJSONObject: outObj, options: [.sortedKeys])
        let out = try JSONDecoder().decode(BlueCatbirdChatSendMessage.Output.self, from: outData)
        XCTAssertEqual(out.acknowledgedSeq, 14)
        XCTAssertEqual(out.prunedCount, 2)
    }
}
