import CryptoKit
import Foundation
import Petrel
import PetrelCatbird
import Testing

@Suite("Invite Link & joinAdd Wire Contracts")
struct InviteLinkContractTests {
    private let convId = "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee"
    private let linkId = "11111111-2222-4333-8444-555555555555"
    private let joinReqId = "99999999-aaaa-4bbb-8ccc-dddddddddddd"
    private let entryId = "00112233-4455-4677-8899-aabbccddeeff"
    private let devId = "22222222-3333-4444-8555-666666666666"
    private let recId = "33333333-4444-4555-8666-777777777777"
    private let transId = "44444444-5555-4666-8777-888888888888"
    private let idemId = "55555555-6666-4777-8888-999999999999"
    private let keyId = String(repeating: "A", count: 43)
    private let bytes12 = Data(repeating: 0x12, count: 12).base64EncodedString()
    private let bytes32 = Data(repeating: 0x22, count: 32).base64EncodedString()
    private let bytes64 = Data(repeating: 0x33, count: 64).base64EncodedString()
    private let ts = "2026-12-02T12:00:00.000Z"

    private static func hexToData(_ hex: String) -> Data {
        var data = Data(capacity: hex.count / 2)
        var idx = hex.startIndex
        while idx < hex.endIndex {
            let next = hex.index(idx, offsetBy: 2)
            let byte = UInt8(hex[idx ..< next], radix: 16)!
            data.append(byte)
            idx = next
        }
        return data
    }

    private static func dataToHex(_ data: Data) -> String {
        data.map { String(format: "%02x", $0) }.joined()
    }

    private static func b64urlNoPad(_ data: Data) -> String {
        data.base64EncodedString()
            .replacingOccurrences(of: "+", with: "-")
            .replacingOccurrences(of: "/", with: "_")
            .replacingOccurrences(of: "=", with: "")
    }

    private func sampleCoords(stateVersion: Int) -> [String: Any] {
        [
            "conversationId": convId,
            "generation": 0,
            "stateVersion": stateVersion,
            "groupId": ["$bytes": bytes32],
            "epoch": 2,
            "groupContextHash": ["$bytes": bytes32],
            "confirmationTag": ["$bytes": bytes32],
            "lifecycle": "active",
        ]
    }

    private func sampleReceipt(seq: Int) -> [String: Any] {
        [
            "conversationId": convId,
            "generation": 0,
            "groupId": ["$bytes": bytes32],
            "epoch": 2,
            "entryId": entryId,
            "seq": seq,
            "senderDid": "did:plc:ewvi7nxzyoun6zhxrhs64oiz",
            "senderDeviceId": devId,
            "archiveCommitment": ["$bytes": bytes32],
            "issuedAtMs": 1_796_212_800_000,
            "sequencerDid": "did:web:chat.catbird.blue",
            "kid": "did:web:chat.catbird.blue#mls-receipt-1",
            "signature": ["$bytes": bytes64],
        ]
    }

    private func sampleJoinAddRecovery(withJoinReq: Bool) -> [String: Any] {
        var obj: [String: Any] = [
            "recoveryRequestId": recId,
            "conversationId": convId,
            "requesterDid": "did:plc:ewvi7nxzyoun6zhxrhs64oiz",
            "requesterDeviceId": devId,
            "recoveryKind": "joinAdd",
            "boundCoordinate": sampleCoords(stateVersion: 5),
            "boundGeneration": 0,
            "inviteLinkId": linkId,
            "reservation": [
                "recoveryRequestId": recId,
                "conversationId": convId,
                "boundCoordinate": sampleCoords(stateVersion: 5),
                "requesterDid": "did:plc:ewvi7nxzyoun6zhxrhs64oiz",
                "requesterDeviceId": devId,
                "requesterKeyId": keyId,
                "requesterAuthGeneration": 1,
                "keyPackageRef": ["$bytes": bytes32],
                "cipherSuite": "MLS_128_MLKEM768X25519_AES128GCM_SHA256_Ed25519",
                "purpose": "leafRecovery",
                "status": "active",
                "expiresAt": "2026-12-09T12:00:00.000Z",
                "keyPackage": [
                    "framing": "mlsMessage",
                    "contentType": "keyPackage",
                    "bytes": ["$bytes": Data(repeating: 0xAA, count: 64).base64EncodedString()],
                    "sha256": ["$bytes": bytes32],
                    "keyPackageRef": ["$bytes": bytes32],
                ],
            ],
            "status": "open",
            "requestedAt": ts,
            "expiresAt": "2026-12-09T12:00:00.000Z",
        ]
        if withJoinReq {
            obj["joinRequestId"] = joinReqId
        }
        return obj
    }

    private func sampleSignedRedemption() -> [String: Any] {
        [
            "body": [
                "$type": "blue.catbird.chat.defs#inviteLinkRedemptionBody",
                "signatureDomain": "CATBIRD-CHAT-INVITE-LINK-REDEEM\u{0000}",
                "conversationId": convId,
                "sequencerDid": "did:web:chat.catbird.blue",
                "inviteLinkId": linkId,
                "transitionId": transId,
                "actorDid": "did:plc:ewvi7nxzyoun6zhxrhs64oiz",
                "actorDeviceId": devId,
                "keyId": keyId,
                "authGeneration": 1,
                "recoveryRequestId": recId,
                "keyPackageRef": ["$bytes": bytes32],
                "linkProofSignature": ["$bytes": bytes64],
                "idempotencyKey": idemId,
                "signedAt": ts,
            ],
            "signature": ["$bytes": bytes64],
        ]
    }

    @Test func fourNewConversationEntryArmsRoundTrip() throws {
        let createdObj: [String: Any] = [
            "$type": "blue.catbird.chat.defs#inviteLinkCreatedEntry",
            "entryId": entryId,
            "conversationId": convId,
            "seq": 3,
            "signedRequest": [
                "body": [
                    "$type": "blue.catbird.chat.defs#inviteLinkCreateBody",
                    "signatureDomain": "CATBIRD-CHAT-INVITE-LINK-CREATE\u{0000}",
                    "conversationId": convId,
                    "transitionId": transId,
                    "actorDid": "did:plc:ewvi7nxzyoun6zhxrhs64oiz",
                    "actorDeviceId": devId,
                    "keyId": keyId,
                    "authGeneration": 1,
                    "prior": sampleCoords(stateVersion: 2),
                    "next": sampleCoords(stateVersion: 3),
                    "inviteLinkId": linkId,
                    "invitePublicKey": ["$bytes": bytes32],
                    "inviteKeyId": keyId,
                    "mode": "open",
                    "maxUses": 10,
                    "previewSha256": ["$bytes": bytes32],
                    "previewNonce": ["$bytes": bytes12],
                    "idempotencyKey": idemId,
                    "signedAt": ts,
                ],
                "signature": ["$bytes": bytes64],
            ],
            "sequencerReceipt": sampleReceipt(seq: 3),
            "receivedAt": ts,
        ]
        let createdEntry = try JSONDecoder().decode(
            BlueCatbirdChatDefs.ConversationEntry.self,
            from: JSONSerialization.data(withJSONObject: createdObj)
        )
        guard case let .blueCatbirdChatDefsInviteLinkCreatedEntry(val) = createdEntry else {
            Issue.record("Expected inviteLinkCreatedEntry")
            return
        }
        #expect(val.seq == 3)

        let revokedObj: [String: Any] = [
            "$type": "blue.catbird.chat.defs#inviteLinkRevokedEntry",
            "entryId": entryId,
            "conversationId": convId,
            "seq": 4,
            "signedRequest": [
                "body": [
                    "$type": "blue.catbird.chat.defs#inviteLinkRevokeBody",
                    "signatureDomain": "CATBIRD-CHAT-INVITE-LINK-REVOKE\u{0000}",
                    "conversationId": convId,
                    "inviteLinkId": linkId,
                    "transitionId": transId,
                    "actorDid": "did:plc:ewvi7nxzyoun6zhxrhs64oiz",
                    "actorDeviceId": devId,
                    "keyId": keyId,
                    "authGeneration": 1,
                    "prior": sampleCoords(stateVersion: 3),
                    "next": sampleCoords(stateVersion: 4),
                    "idempotencyKey": idemId,
                    "signedAt": ts,
                ],
                "signature": ["$bytes": bytes64],
            ],
            "sequencerReceipt": sampleReceipt(seq: 4),
            "receivedAt": ts,
        ]
        let revokedEntry = try JSONDecoder().decode(
            BlueCatbirdChatDefs.ConversationEntry.self,
            from: JSONSerialization.data(withJSONObject: revokedObj)
        )
        guard case .blueCatbirdChatDefsInviteLinkRevokedEntry = revokedEntry else {
            Issue.record("Expected inviteLinkRevokedEntry")
            return
        }

        let redemptionObj: [String: Any] = [
            "$type": "blue.catbird.chat.defs#inviteLinkRedemptionEntry",
            "entryId": entryId,
            "conversationId": convId,
            "seq": 5,
            "signedRequest": sampleSignedRedemption(),
            "next": sampleCoords(stateVersion: 5),
            "recovery": sampleJoinAddRecovery(withJoinReq: false),
            "sequencerReceipt": sampleReceipt(seq: 5),
            "receivedAt": ts,
        ]
        let redemptionEntry = try JSONDecoder().decode(
            BlueCatbirdChatDefs.ConversationEntry.self,
            from: JSONSerialization.data(withJSONObject: redemptionObj)
        )
        guard case let .blueCatbirdChatDefsInviteLinkRedemptionEntry(red) = redemptionEntry else {
            Issue.record("Expected inviteLinkRedemptionEntry")
            return
        }
        #expect(red.recovery.recoveryKind.rawValue == "joinAdd")
        #expect(red.recovery.boundGeneration == 0)
        #expect(red.recovery.inviteLinkId == linkId)

        let approvedObj: [String: Any] = [
            "$type": "blue.catbird.chat.defs#joinRequestApprovedEntry",
            "entryId": entryId,
            "conversationId": convId,
            "seq": 6,
            "signedRequest": [
                "body": [
                    "$type": "blue.catbird.chat.defs#joinRequestApproveBody",
                    "signatureDomain": "CATBIRD-CHAT-JOIN-REQUEST-APPROVE\u{0000}",
                    "conversationId": convId,
                    "joinRequestId": joinReqId,
                    "joinRequestDigest": ["$bytes": bytes32],
                    "decision": "approve",
                    "transitionId": transId,
                    "actorDid": "did:plc:ewvi7nxzyoun6zhxrhs64oiz",
                    "actorDeviceId": devId,
                    "keyId": keyId,
                    "authGeneration": 1,
                    "prior": sampleCoords(stateVersion: 5),
                    "next": sampleCoords(stateVersion: 6),
                    "idempotencyKey": idemId,
                    "signedAt": ts,
                ],
                "signature": ["$bytes": bytes64],
            ],
            "redemptionRequest": sampleSignedRedemption(),
            "recovery": sampleJoinAddRecovery(withJoinReq: true),
            "sequencerReceipt": sampleReceipt(seq: 6),
            "receivedAt": ts,
        ]
        let approvedEntry = try JSONDecoder().decode(
            BlueCatbirdChatDefs.ConversationEntry.self,
            from: JSONSerialization.data(withJSONObject: approvedObj)
        )
        guard case let .blueCatbirdChatDefsJoinRequestApprovedEntry(app) = approvedEntry else {
            Issue.record("Expected joinRequestApprovedEntry")
            return
        }
        #expect(app.recovery?.joinRequestId == joinReqId)
    }

    @Test func joinRequestEventPushWakesAndInviteLinkSecretRoundTrip() throws {
        let evObj: [String: Any] = [
            "$type": "blue.catbird.chat.defs#joinRequestEvent",
            "kind": "requested",
            "conversationId": convId,
            "sequencerDid": "did:web:chat.catbird.blue",
            "inviteLinkId": linkId,
            "joinRequestId": joinReqId,
            "requesterDid": "did:plc:ewvi7nxzyoun6zhxrhs64oiz",
        ]
        let payload = try JSONDecoder().decode(
            BlueCatbirdChatDefs.ProtocolEventPayload.self,
            from: JSONSerialization.data(withJSONObject: evObj)
        )
        guard case let .blueCatbirdChatDefsJoinRequestEvent(jr) = payload else {
            Issue.record("Expected joinRequestEvent")
            return
        }
        #expect(jr.kind.rawValue == "requested")

        for wakeKind in ["group_join_fulfillment_needed", "group_join_request_pending"] {
            let wakeObj: [String: Any] = [
                "wakeKind": wakeKind,
                "conversationId": convId,
                "generation": 0,
                "seq": 5,
                "epoch": 2,
            ]
            let wake = try JSONDecoder().decode(
                BlueCatbirdPushDeliver.WakePayload.self,
                from: JSONSerialization.data(withJSONObject: wakeObj)
            )
            #expect(wake.wakeKind.rawValue == wakeKind)
        }

        let secretJson = """
        {
            "$type": "blue.catbird.labyrinth.inviteLinkSecret",
            "ciphertext": {"$bytes": "\(bytes64)"},
            "epoch": 11,
            "updatedAt": "2026-12-02T12:00:00Z"
        }
        """.data(using: .utf8)!
        let secretRec = try JSONDecoder().decode(BlueCatbirdLabyrinthInviteLinkSecret.self, from: secretJson)
        #expect(secretRec.epoch == 11)
        #expect(secretRec.ciphertext.data.count == 64)

        let previewOut = try JSONDecoder().decode(
            BlueCatbirdChatGetInviteLinkPreview.Output.self,
            from: JSONSerialization.data(withJSONObject: [
                "inviteLinkId": linkId,
                "active": false,
                "inactiveReason": "unavailable",
            ])
        )
        #expect(previewOut.active == false)
        #expect(previewOut.inactiveReason?.rawValue == "unavailable")
    }

    @Test func goldenVectorsManifestCryptoKitCrossVerification() throws {
        var dir = URL(fileURLWithPath: #filePath)
        var manifestURL: URL?
        for _ in 0 ..< 8 {
            dir = dir.deletingLastPathComponent()
            let candidate = dir.appendingPathComponent("docs/generated-artifacts/chat-invite-link-v1/manifest.json")
            if FileManager.default.fileExists(atPath: candidate.path) {
                manifestURL = candidate
                break
            }
        }
        guard let url = manifestURL else {
            // Standalone CI checkout without parent workspace docs/ directory.
            return
        }
        let doc = try #require(JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: Any])
        let constants = try #require(doc["constants"] as? [String: Any])
        let infoSigning = try #require(constants["hkdfInfoSigningKey"] as? String)
        let infoPreview = try #require(constants["hkdfInfoPreviewKey"] as? String)

        // 1. HKDF + Ed25519 + inviteKeyId
        let hkdfVectors = try #require(doc["hkdfVectors"] as? [[String: Any]])
        #expect(hkdfVectors.count >= 2)
        for v in hkdfVectors {
            let secret = Self.hexToData(try #require(v["inviteSecretHex"] as? String))
            let seedKey = HKDF<SHA256>.deriveKey(
                inputKeyMaterial: SymmetricKey(data: secret),
                salt: Data(),
                info: Data(infoSigning.utf8),
                outputByteCount: 32
            )
            let seedData = seedKey.withUnsafeBytes { Data($0) }
            #expect(Self.dataToHex(seedData) == (v["inviteSigningSeedHex"] as? String))

            let signingKey = try Curve25519.Signing.PrivateKey(rawRepresentation: seedData)
            let pubRaw = signingKey.publicKey.rawRepresentation
            #expect(Self.dataToHex(pubRaw) == (v["invitePublicKeyHex"] as? String))
            let pubHash = Data(SHA256.hash(data: pubRaw))
            #expect(Self.dataToHex(pubHash) == (v["invitePublicKeySha256Hex"] as? String))
            #expect(Self.b64urlNoPad(pubHash) == (v["inviteKeyId"] as? String))

            let previewKey = HKDF<SHA256>.deriveKey(
                inputKeyMaterial: SymmetricKey(data: secret),
                salt: Data(),
                info: Data(infoPreview.utf8),
                outputByteCount: 32
            )
            #expect(Self.dataToHex(previewKey.withUnsafeBytes { Data($0) }) == (v["invitePreviewKeyHex"] as? String))
        }

        // 2. Preview AES-256-GCM + AAD
        let previewVectors = try #require(doc["previewVectors"] as? [[String: Any]])
        #expect(previewVectors.count >= 2)
        for v in previewVectors {
            let key = SymmetricKey(data: Self.hexToData(try #require(v["invitePreviewKeyHex"] as? String)))
            let nonce = try AES.GCM.Nonce(data: Self.hexToData(try #require(v["previewNonceHex"] as? String)))
            let plaintext = Self.hexToData(try #require(v["plaintextDagCborHex"] as? String))
            let aad = Self.hexToData(try #require(v["aadBytesHex"] as? String))
            let expectedCtTag = Self.hexToData(try #require(v["encryptedPreviewHex"] as? String))

            let sealed = try AES.GCM.seal(plaintext, using: key, nonce: nonce, authenticating: aad)
            let combined = sealed.ciphertext + sealed.tag
            #expect(combined == expectedCtTag)
            #expect(Self.dataToHex(Data(SHA256.hash(data: combined))) == (v["previewSha256Hex"] as? String))

            let opened = try AES.GCM.open(
                AES.GCM.SealedBox(nonce: nonce, ciphertext: expectedCtTag.dropLast(16), tag: expectedCtTag.suffix(16)),
                using: key,
                authenticating: aad
            )
            #expect(opened == plaintext)
        }

        // 3. sk_inv linkProofSignature
        let proofVectors = try #require(doc["linkProofVectors"] as? [[String: Any]])
        for v in proofVectors {
            let seed = Self.hexToData(try #require(v["inviteSigningSeedHex"] as? String))
            let pub = Self.hexToData(try #require(v["invitePublicKeyHex"] as? String))
            let transcript = Self.hexToData(try #require(v["transcriptHex"] as? String))
            let expectedSig = Self.hexToData(try #require(v["linkProofSignatureHex"] as? String))

            let privKey = try Curve25519.Signing.PrivateKey(rawRepresentation: seed)
            let sig = try privKey.signature(for: transcript)
            let pubKey = try Curve25519.Signing.PublicKey(rawRepresentation: pub)
            // Apple CryptoKit uses hedged Ed25519 nonces; both the freshly signed
            // signature and the deterministic RFC 8032 golden signature must verify.
            #expect(pubKey.isValidSignature(sig, for: transcript))
            #expect(pubKey.isValidSignature(expectedSig, for: transcript))
        }

        // 4. Redeem commitment & device signature
        let commitVectors = try #require(doc["redeemCommitmentVectors"] as? [[String: Any]])
        for v in commitVectors {
            let devPub = try Curve25519.Signing.PublicKey(
                rawRepresentation: Self.hexToData(try #require(v["redeemerDevicePublicKeyHex"] as? String))
            )
            let transcript = Self.hexToData(try #require(v["redemptionTranscriptHex"] as? String))
            let devSig = Self.hexToData(try #require(v["deviceSignatureHex"] as? String))
            #expect(devPub.isValidSignature(devSig, for: transcript))

            let reqDigest = Data(SHA256.hash(data: transcript))
            #expect(Self.dataToHex(reqDigest) == (v["requestDigestHex"] as? String))

            let preimage = Self.hexToData(try #require(v["commitmentPreimageHex"] as? String))
            #expect(Self.dataToHex(Data(SHA256.hash(data: preimage))) == (v["archiveCommitmentHex"] as? String))
        }

        // 5. Denied DID hashes
        let deniedVectors = try #require(doc["deniedDidVectors"] as? [[String: Any]])
        for v in deniedVectors {
            let preimage = Self.hexToData(try #require(v["preimageHex"] as? String))
            #expect(Self.dataToHex(Data(SHA256.hash(data: preimage))) == (v["deniedDidHashHex"] as? String))
        }
    }
}
