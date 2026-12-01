import Foundation
import Petrel
import PetrelCatbird
import Testing

@Suite("Labyrinth purgeMailbox contract")
struct PurgeMailboxContractTests {
    @Test
    func decodesRestartEpochNumberAndLegacyEmptyObject() throws {
        let withRestart = try JSONDecoder().decode(
            BlueCatbirdLabyrinthPurgeMailbox.Output.self,
            from: Data(#"{"restartEpochNumber":5}"#.utf8)
        )
        #expect(withRestart.restartEpochNumber == 5)

        let zeroRestart = try JSONDecoder().decode(
            BlueCatbirdLabyrinthPurgeMailbox.Output.self,
            from: Data(#"{"restartEpochNumber":0}"#.utf8)
        )
        #expect(zeroRestart.restartEpochNumber == 0)

        let legacyEmpty = try JSONDecoder().decode(
            BlueCatbirdLabyrinthPurgeMailbox.Output.self,
            from: Data(#"{}"#.utf8)
        )
        #expect(legacyEmpty.restartEpochNumber == nil)
    }
}
