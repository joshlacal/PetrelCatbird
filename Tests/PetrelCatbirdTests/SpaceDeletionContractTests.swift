import Foundation
import Petrel
import PetrelCatbird
import Testing

@Suite("Partridge Clean-Slate P0/P1 Wire Contracts")
struct SpaceDeletionContractTests {
    private let devId = "22222222-3333-4444-8555-666666666666"
    private let approverDevId = "11111111-2222-4333-8444-555555555555"
    private let convId = "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee"
    private let b16 = Data(repeating: 0x01, count: 16).base64EncodedString()
    private let b32 = Data(repeating: 0x22, count: 32).base64EncodedString()
    private let b64 = Data(repeating: 0x33, count: 64).base64EncodedString()
    private let b1216 = Data(repeating: 0x44, count: 1216).base64EncodedString()

    @Test
    func publishEpochHeadRequiresPromotionSigAndTypedErrors() throws {
        let epochObj: [String: Any] = [
            "epochNumber": 2,
            "authPubkey": ["$bytes": b32],
            "encryptionPubkey": ["$bytes": b1216],
            "signingPubkey": ["$bytes": b32],
            "membersHash": ["$bytes": b32],
            "epochHead": ["$bytes": b32],
            "selfSig": ["$bytes": b64],
            "attestation": [
                "transportPubkey": ["$bytes": b32],
                "sig": ["$bytes": b64]
            ]
        ]
        let missing = try JSONSerialization.data(withJSONObject: ["epoch": epochObj])
        #expect(throws: (any Swift.Error).self) {
            _ = try JSONDecoder().decode(BlueCatbirdPartridgePublishEpochHead.Input.self, from: missing)
        }
        let valid = try JSONSerialization.data(withJSONObject: [
            "epoch": epochObj,
            "promotionSig": ["$bytes": b64]
        ])
        let decoded = try JSONDecoder().decode(BlueCatbirdPartridgePublishEpochHead.Input.self, from: valid)
        #expect(decoded.promotionSig.data.count == 64)
        #expect(BlueCatbirdPartridgePublishEpochHead.Error.partridgeDeviceNotBound.rawValue == "PartridgeDeviceNotBound")
    }

    @Test
    func getChatDeviceKeysRequiresDeviceIdAndVirtualDeviceCarriesRpId() throws {
        let keyJson = try JSONSerialization.data(withJSONObject: [
            "deviceId": devId,
            "keyId": "key-1",
            "signingPublicKey": ["$bytes": b32],
            "createdAt": "2026-12-14T10:00:00Z",
            "status": "active",
            "verificationTier": "verified"
        ])
        let key = try JSONDecoder().decode(BlueCatbirdPartridgeGetChatDeviceKeys.ChatDeviceKey.self, from: keyJson)
        #expect(key.deviceId == devId)
        #expect(key.status == "active")
        #expect(key.verificationTier == "verified")

        let vdJson = try JSONSerialization.data(withJSONObject: [
            "$type": "blue.catbird.partridge.virtualDevice",
            "formatVersion": 2,
            "vdeviceId": ["$bytes": b16],
            "encryptedDeviceKeyPriv": ["$bytes": b64],
            "encryptedEpochStorageKeyPriv": ["$bytes": b64],
            "encryptedEpochRootKey": ["$bytes": b64],
            "encryptedEpochNumber": ["$bytes": b32],
            "deviceKeyPubkey": ["$bytes": b32],
            "epochStorageKeyPubkey": ["$bytes": b1216],
            "epochStorageKeySig": ["$bytes": b64],
            "mechanism": "passkey",
            "rpId": "passkey.catbird.blue",
            "createdAt": "2026-12-14T10:00:00Z"
        ])
        let virtualDevice = try JSONDecoder().decode(BlueCatbirdPartridgeVirtualDevice.self, from: vdJson)
        #expect(virtualDevice.rpId == "passkey.catbird.blue")
    }

    @Test
    func leafRecoveryAdmissionProofUnionsAndDeviceUnattestedErrorDecode() throws {
        let coords: [String: Any] = [
            "conversationId": convId,
            "generation": 0,
            "stateVersion": 2,
            "groupId": ["$bytes": b32],
            "epoch": 1,
            "groupContextHash": ["$bytes": b32],
            "confirmationTag": ["$bytes": b32],
            "lifecycle": "active"
        ]
        let siblingBodyJson = try JSONSerialization.data(withJSONObject: [
            "signatureDomain": "CATBIRD-CHAT-LEAF-RECOVERY-REQUEST\u{0000}",
            "recoveryRequestId": convId,
            "actorDid": "did:plc:ewvi7nxzyoun6zhxrhs64oiz",
            "actorDeviceId": devId,
            "keyId": String(repeating: "A", count: 43),
            "authGeneration": 1,
            "prior": coords,
            "recoveryKind": "add",
            "idempotencyKey": convId,
            "signedAt": "2026-12-14T10:00:00.000Z",
            "admissionProof": [
                "$type": "blue.catbird.chat.defs#siblingLeafApproval",
                "approverDeviceId": approverDevId,
                "approverKeyId": String(repeating: "B", count: 43),
                "approverSigningPublicKey": ["$bytes": b32],
                "requesterDeviceId": devId,
                "requesterSigningPublicKey": ["$bytes": b32],
                "requesterAuthGeneration": 1,
                "issuedAt": "2026-12-14T10:00:00.000Z",
                "signature": ["$bytes": b64]
            ]
        ])
        let body = try JSONDecoder().decode(BlueCatbirdChatDefs.LeafRecoveryRequestBody.self, from: siblingBodyJson)
        guard case let .blueCatbirdChatDefsSiblingLeafApproval(proof) = body.admissionProof else {
            Issue.record("Expected siblingLeafApproval union arm")
            return
        }
        #expect(proof.approverDeviceId == approverDevId)

        let errBody = Data(#"{"error":"DeviceUnattested","message":"unattested device"}"#.utf8)
        let parsedErr = try #require(ATProtoErrorParser.parse(
            data: errBody,
            statusCode: 403,
            errorType: BlueCatbirdChatRequestLeafRecovery.Error.self
        ))
        #expect(parsedErr.error == .deviceUnattested)
    }
}
