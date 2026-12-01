import Foundation
import Petrel
import PetrelCatbird
import Testing

@Suite("Chat cipherSuite 0x0010 contract")
struct CipherSuite0x0010ContractTests {
    @Test
    func draft08SuiteRoundTripsAndRetiredSuiteDecodesAsUnknown() throws {
        let suite = BlueCatbirdChatDefs.DefsCipherSuite
            .value_MLS_u5f_128_u5f_MLKEM768X25519_u5f_AES128GCM_u5f_SHA256_u5f_Ed25519
        #expect(suite.rawValue == "MLS_128_MLKEM768X25519_AES128GCM_SHA256_Ed25519")

        let encoded = try JSONEncoder().encode(suite)
        let decoded = try JSONDecoder().decode(BlueCatbirdChatDefs.DefsCipherSuite.self, from: encoded)
        #expect(decoded == suite)

        let retiredJSON = Data(#""MLS_256_XWING_CHACHA20POLY1305_SHA256_Ed25519""#.utf8)
        let retired = try JSONDecoder().decode(BlueCatbirdChatDefs.DefsCipherSuite.self, from: retiredJSON)
        #expect(retired == .unknown("MLS_256_XWING_CHACHA20POLY1305_SHA256_Ed25519"))
    }
}
