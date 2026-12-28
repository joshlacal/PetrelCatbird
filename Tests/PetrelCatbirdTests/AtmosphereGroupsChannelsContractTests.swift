import Foundation
import Petrel
import PetrelCatbird
import Testing

@Suite("Atmosphere Groups & MLS Channels Phase 1–4 Contracts")
struct AtmosphereGroupsChannelsContractTests {
    private let uuid = "11111111-2222-4333-8444-555555555555"
    private let keyId = String(repeating: "A", count: 43)
    private let bytes32 = Data(repeating: 0x22, count: 32).base64EncodedString()
    private let bytes64 = Data(repeating: 0x33, count: 64).base64EncodedString()
    private let timestamp = "2026-12-28T12:00:00.000Z"

    @Test func workspaceConfigAndCategoryRecordsRoundTrip() throws {
        let cfgData = try JSONSerialization.data(withJSONObject: [
            "$type": "blue.catbird.chat.workspaceConfig",
            "defaultSequencerDid": "did:web:chat.catbird.blue",
            "archiveIndexerDid": "did:web:archive.catbird.blue",
            "defaultChannelSpace": "at:space/did:plc:ewvi7nxzyoun6zhxrhs64oiz/blue.catbird.chat.channels/default",
            "defaultChannelId": uuid,
            "defaultHistoryVisibility": "shared",
            "createdAt": timestamp
        ])
        let cfg = try JSONDecoder().decode(BlueCatbirdChatWorkspaceConfig.self, from: cfgData)
        #expect(cfg.defaultSequencerDid.description == "did:web:chat.catbird.blue")
        #expect(cfg.archiveIndexerDid?.description == "did:web:archive.catbird.blue")
        #expect(cfg.defaultChannelId == uuid)

        let catData = try JSONSerialization.data(withJSONObject: [
            "$type": "blue.catbird.chat.category",
            "name": "Engineering",
            "order": 100,
            "collapsedByDefault": false,
            "createdAt": timestamp
        ])
        let cat = try JSONDecoder().decode(BlueCatbirdChatCategory.self, from: catData)
        #expect(cat.name == "Engineering")
        #expect(cat.order == 100)
    }

    @Test func channelRecordClosedUnionsAndPolicyRoundTrip() throws {
        let channelData = try JSONSerialization.data(withJSONObject: [
            "$type": "blue.catbird.chat.channel",
            "channelMode": "mls",
            "conversationId": uuid,
            "sequencerDid": "did:web:chat.catbird.blue",
            "categoryRkey": "3l2aaaaaaaaaa",
            "name": "general",
            "topic": "Team chat",
            "order": 100,
            "historyVisibility": [
                "$type": "blue.catbird.chat.channel#historyShared",
                "rollingDays": 90
            ],
            "postPolicy": "moderatorsAndAdmins",
            "joinAccess": [
                "$type": "blue.catbird.chat.channel#delegationAccess",
                "approvalRequired": true
            ],
            "archived": false,
            "createdAt": timestamp
        ])
        let channel = try JSONDecoder().decode(BlueCatbirdChatChannel.self, from: channelData)
        #expect(channel.name == "general")
        #expect(channel.postPolicy.rawValue == "moderatorsAndAdmins")
        guard case let .blueCatbirdChatChannelHistoryShared(shared) = channel.historyVisibility else {
            Issue.record("Expected historyShared union arm")
            return
        }
        #expect(shared.rollingDays == 90)
        guard case let .blueCatbirdChatChannelDelegationAccess(access) = channel.joinAccess else {
            Issue.record("Expected delegationAccess union arm")
            return
        }
        #expect(access.approvalRequired == true)
    }

    @Test func channelKindModeratorRoleAndOd1cKnockWithoutInviteLinkIdDecode() throws {
        let kind = try JSONDecoder().decode(BlueCatbirdChatDefs.DefsConversationKind.self, from: Data("\"channel\"".utf8))
        #expect(kind.rawValue == "channel")

        let role = try JSONDecoder().decode(BlueCatbirdChatDefs.DefsMemberRole.self, from: Data("\"moderator\"".utf8))
        #expect(role.rawValue == "moderator")

        let bindingData = try JSONSerialization.data(withJSONObject: [
            "groupDid": "did:plc:ewvi7nxzyoun6zhxrhs64oiz",
            "channelSpaceUri": "at:space/did:plc:ewvi7nxzyoun6zhxrhs64oiz/blue.catbird.chat.channels/default",
            "channelRkey": "3l2aaaaaaaaaa",
            "channelMode": "mls",
            "historyPolicy": "shared",
            "postPolicy": "adminsOnly"
        ])
        let binding = try JSONDecoder().decode(BlueCatbirdChatDefs.WorkspaceBinding.self, from: bindingData)
        #expect(binding.groupDid.description == "did:plc:ewvi7nxzyoun6zhxrhs64oiz")
        #expect(binding.postPolicy?.rawValue == "adminsOnly")

        let knockData = try JSONSerialization.data(withJSONObject: [
            "signatureDomain": "CATBIRD-CHAT-INVITE-LINK-REDEEM\u{0000}",
            "conversationId": uuid,
            "sequencerDid": "did:web:chat.catbird.blue",
            "transitionId": uuid,
            "actorDid": "did:plc:ewvi7nxzyoun6zhxrhs64oiz",
            "actorDeviceId": uuid,
            "keyId": keyId,
            "authGeneration": 1,
            "recoveryRequestId": uuid,
            "keyPackageRef": ["$bytes": bytes32],
            "idempotencyKey": uuid,
            "signedAt": timestamp
        ])
        let knock = try JSONDecoder().decode(BlueCatbirdChatDefs.InviteLinkRedemptionBody.self, from: knockData)
        #expect(knock.inviteLinkId == nil)
        #expect(knock.linkProofSignature == nil)
    }

    @Test func phase2To4EndpointsAndPartridgeV2RecordsDecode() throws {
        let jwtHeader = Data(#"{"alg":"ES256"}"#.utf8).base64EncodedString().replacingOccurrences(of: "=", with: "")
        let admissionClaims = Data(#"{"sub":"did:plc:ewvi7nxzyoun6zhxrhs64oiz"}"#.utf8)
            .base64EncodedString().replacingOccurrences(of: "=", with: "")
        let admissionData = try JSONSerialization.data(withJSONObject: [
            "token": "\(jwtHeader).\(admissionClaims).c2ln",
            "expiresAt": timestamp,
            "groupHostDid": "did:web:groups.catbird.blue",
            "issuerDid": "did:web:catbird.blue",
            "remainingQuota": 4
        ])
        let admission = try JSONDecoder().decode(BlueCatbirdChatRequestWorkspaceAdmission.Output.self, from: admissionData)
        #expect(admission.groupHostDid.description == "did:web:groups.catbird.blue")
        #expect(admission.remainingQuota == 4)

        let archiveClaims = Data(#"{"sub":"11111111-2222-4333-8444-555555555555"}"#.utf8)
            .base64EncodedString().replacingOccurrences(of: "=", with: "")
        let tokenOutData = try JSONSerialization.data(withJSONObject: [
            "token": "\(jwtHeader).\(archiveClaims).c2ln",
            "sequencerDid": "did:web:chat.catbird.blue",
            "kid": "did:web:chat.catbird.blue#mls-receipt-1",
            "audience": "did:web:archive.catbird.blue",
            "expiresAt": timestamp
        ])
        let archiveToken = try JSONDecoder().decode(BlueCatbirdChatGetChannelArchiveToken.Output.self, from: tokenOutData)
        #expect(archiveToken.audience.description == "did:web:archive.catbird.blue")

        let keyringData = try JSONSerialization.data(withJSONObject: [
            "$type": "blue.catbird.partridge.channelKeyring",
            "conversationId": uuid,
            "generation": 0,
            "chunkIndex": 0,
            "entryCount": 12,
            "ciphertext": ["$bytes": bytes64],
            "epoch": 5,
            "updatedAt": timestamp
        ])
        let keyring = try JSONDecoder().decode(BlueCatbirdPartridgeChannelKeyring.self, from: keyringData)
        #expect(keyring.entryCount == 12)

        let eraLinkData = try JSONSerialization.data(withJSONObject: [
            "$type": "blue.catbird.partridge.eraLink",
            "conversationId": uuid,
            "generation": 0,
            "eraId": 1,
            "openingEpoch": 7,
            "ciphertext": ["$bytes": bytes64],
            "createdAt": timestamp
        ])
        let eraLink = try JSONDecoder().decode(BlueCatbirdPartridgeEraLink.self, from: eraLinkData)
        #expect(eraLink.eraId == 1)
        #expect(eraLink.openingEpoch == 7)
    }
}
