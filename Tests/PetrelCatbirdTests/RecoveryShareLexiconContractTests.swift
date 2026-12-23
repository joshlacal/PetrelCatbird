import Foundation
import Petrel
import PetrelCatbird
import XCTest

/// Contract for the six erasable recovery-share methods (v2 hybrid PQ transit seal).
final class RecoveryShareLexiconContractTests: XCTestCase {
    private static let vdeviceId = Data((0x00 ..< 0x10).map { UInt8($0) })

    private static func bytes(_ data: Data) -> [String: String] {
        ["$bytes": data.base64EncodedString()]
    }

    private static func jsonObject(_ value: some Encodable) throws -> [String: Any] {
        let data = try JSONEncoder().encode(value)
        return try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
    }

    func testGetRecoveryShareCarriesTheFetchTokenAndHybridPQKeyInTheBody() throws {
        let input = BlueCatbirdPartridgeGetRecoveryShare.Input(
            vdeviceId: Bytes(data: Self.vdeviceId),
            fetchToken: Bytes(data: Data(repeating: 0x21, count: 32)),
            recipientPublicKey: Bytes(data: Data(repeating: 0x22, count: 1216))
        )
        let object = try Self.jsonObject(input)
        XCTAssertEqual(Set(object.keys), ["vdeviceId", "fetchToken", "recipientPublicKey"])
    }

    func testGetRecoveryShareDAGCBORUsesCanonicalByteStrings() throws {
        let fetchToken = Data(repeating: 0x80, count: 32)
        let publicKey = Data(repeating: 0xFF, count: 1216)
        // A canonical three-entry map. Keys are ordered by encoded length.
        var wire = Data([0xA3, 0x69])
        wire.append(contentsOf: "vdeviceId".utf8)
        wire.append(0x50)
        wire.append(Self.vdeviceId)
        wire.append(0x6A)
        wire.append(contentsOf: "fetchToken".utf8)
        wire.append(contentsOf: [0x58, 0x20])
        wire.append(fetchToken)
        wire.append(0x72)
        wire.append(contentsOf: "recipientPublicKey".utf8)
        // 1216 = 0x04C0 -> CBOR major type 2, 2-byte uint length (0x59 0x04 0xC0)
        wire.append(contentsOf: [0x59, 0x04, 0xC0])
        wire.append(publicKey)

        let decoded: BlueCatbirdPartridgeGetRecoveryShare.Input = try DAGCBOR.decode(wire)
        XCTAssertEqual(decoded.vdeviceId.data, Self.vdeviceId)
        XCTAssertEqual(decoded.fetchToken.data, fetchToken)
        XCTAssertEqual(decoded.recipientPublicKey.data, publicKey)
        XCTAssertNil(decoded.purpose)
        XCTAssertEqual(try DAGCBOR.encode(decoded), wire)
    }

    func testGetRecoveryShareOutputIsSealedNotPlain() throws {
        let json = try JSONSerialization.data(withJSONObject: [
            "vdeviceId": Self.bytes(Self.vdeviceId),
            "enc": Self.bytes(Data(repeating: 0x31, count: 1120)),
            "sealedShare": Self.bytes(Data(repeating: 0x32, count: 48)),
        ])
        let output = try JSONDecoder().decode(BlueCatbirdPartridgeGetRecoveryShare.Output.self, from: json)
        XCTAssertEqual(output.vdeviceId.data, Self.vdeviceId)
        XCTAssertEqual(output.enc.data, Data(repeating: 0x31, count: 1120))
        XCTAssertEqual(output.sealedShare.data, Data(repeating: 0x32, count: 48))
        XCTAssertNil(try Self.jsonObject(output)["share"])
    }

    func testGetRecoveryShareCapabilitiesAdvertisesV2HybridPQSuite() throws {
        let json = try JSONSerialization.data(withJSONObject: [
            "supported": true,
            "version": 2,
            "hpkeSuite": "HYBRID_MLKEM768_X25519_HKDF_SHA256_AES_256_GCM",
            "keyId": "kek-2026-12"
        ])
        let output = try JSONDecoder().decode(BlueCatbirdPartridgeGetRecoveryShareCapabilities.Output.self, from: json)
        XCTAssertTrue(output.supported)
        XCTAssertEqual(output.version, 2)
        XCTAssertEqual(output.hpkeSuite, "HYBRID_MLKEM768_X25519_HKDF_SHA256_AES_256_GCM")
        XCTAssertEqual(output.keyId, "kek-2026-12")
    }

    func testRecoveryShareMethodsExposeTypedErrors() {
        XCTAssertEqual(BlueCatbirdPartridgeGetRecoveryShare.Error.recoveryShareUnavailable.rawValue, "RecoveryShareUnavailable")
        XCTAssertEqual(BlueCatbirdPartridgePutRecoveryShare.Error.recoveryShareConflict.rawValue, "RecoveryShareConflict")
        XCTAssertEqual(BlueCatbirdPartridgePutRecoveryShare.Error.recoveryShareLimitReached.rawValue, "RecoveryShareLimitReached")
        XCTAssertEqual(BlueCatbirdPartridgeDeleteRecoveryShare.Error.recoveryShareNotFound.rawValue, "RecoveryShareNotFound")
    }

    func testPutRecoveryShareInputCarriesShareVerifierAndMechanism() throws {
        let input = BlueCatbirdPartridgePutRecoveryShare.Input(
            vdeviceId: Bytes(data: Self.vdeviceId),
            share: Bytes(data: Data(repeating: 0x41, count: 32)),
            fetchVerifier: Bytes(data: Data(repeating: 0x42, count: 32)),
            mechanism: "passkey"
        )
        let object = try Self.jsonObject(input)
        XCTAssertEqual(Set(object.keys), ["vdeviceId", "share", "fetchVerifier", "mechanism"])
        XCTAssertEqual(object["mechanism"] as? String, "passkey")
    }

    func testDeleteRecoveryShareOutputDecodesWithAndWithoutReceipt() throws {
        let withReceipt = try JSONSerialization.data(withJSONObject: [
            "vdeviceId": Self.bytes(Self.vdeviceId),
            "deletedAt": "2026-11-16T12:00:00.000Z",
            "receipt": [
                "keyId": "did:web:mlschat.catbird.blue#atproto",
                "signature": Self.bytes(Data(repeating: 0x51, count: 64)),
            ],
        ])
        let decoded = try JSONDecoder().decode(BlueCatbirdPartridgeDeleteRecoveryShare.Output.self, from: withReceipt)
        XCTAssertEqual(decoded.receipt?.keyId, "did:web:mlschat.catbird.blue#atproto")
        XCTAssertEqual(decoded.receipt?.signature.data, Data(repeating: 0x51, count: 64))

        let withoutReceipt = try JSONSerialization.data(withJSONObject: [
            "vdeviceId": Self.bytes(Self.vdeviceId),
            "deletedAt": "2026-11-16T12:00:00.000Z",
        ])
        let bare = try JSONDecoder().decode(BlueCatbirdPartridgeDeleteRecoveryShare.Output.self, from: withoutReceipt)
        XCTAssertNil(bare.receipt)
    }

    func testRecoveryShareListsDecode() throws {
        let shares = try JSONSerialization.data(withJSONObject: [
            "shares": [[
                "vdeviceId": Self.bytes(Self.vdeviceId),
                "mechanism": "code",
                "createdAt": "2026-11-16T12:00:00.000Z",
                "fetchCount": 3,
            ]],
        ])
        let list = try JSONDecoder().decode(BlueCatbirdPartridgeListRecoveryShares.Output.self, from: shares)
        XCTAssertEqual(list.shares.count, 1)
        XCTAssertEqual(list.shares.first?.fetchCount, 3)

        let events = try JSONSerialization.data(withJSONObject: [
            "events": [[
                "id": "e1",
                "vdeviceId": Self.bytes(Self.vdeviceId),
                "kind": "fetch",
                "actorDeviceId": "0f1e2d3c-4b5a-4968-8776-655443322110",
                "at": "2026-11-16T12:00:00.000Z",
            ]],
            "cursor": "e1",
        ])
        let log = try JSONDecoder().decode(BlueCatbirdPartridgeListRecoveryShareEvents.Output.self, from: events)
        XCTAssertEqual(log.events.count, 1)
        XCTAssertEqual(log.cursor, "e1")
        let event = try Self.jsonObject(XCTUnwrap(log.events.first))
        XCTAssertEqual(event["kind"] as? String, "fetch")
    }

    func testRecoveryShareListDecodesOptionalVerifyReadTracking() throws {
        let share: [String: Any] = [
            "vdeviceId": Self.bytes(Self.vdeviceId),
            "mechanism": "code",
            "createdAt": "2026-11-16T12:00:00.000Z",
            "fetchCount": 0,
        ]
        let tracked = share.merging([
            "verifyCount": 2,
            "lastVerifiedAt": "2026-11-17T08:30:00.000Z",
        ]) { _, new in new }
        let json = try JSONSerialization.data(withJSONObject: ["shares": [tracked, share]])
        let list = try JSONDecoder().decode(BlueCatbirdPartridgeListRecoveryShares.Output.self, from: json)
        XCTAssertEqual(list.shares.count, 2)

        XCTAssertEqual(list.shares[0].verifyCount, 2)
        XCTAssertNotNil(list.shares[0].lastVerifiedAt)
        XCTAssertEqual(
            try Self.jsonObject(list.shares[0])["lastVerifiedAt"] as? String,
            "2026-11-17T08:30:00.000Z"
        )

        // A server that does not count verify reads separately omits both.
        XCTAssertNil(list.shares[1].verifyCount)
        XCTAssertNil(list.shares[1].lastVerifiedAt)
        let bare = try Self.jsonObject(list.shares[1])
        XCTAssertNil(bare["verifyCount"])
        XCTAssertNil(bare["lastVerifiedAt"])
    }
}
