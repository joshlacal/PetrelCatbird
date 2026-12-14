package blue.catbird.petrel.generated

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNotEquals
import kotlin.test.assertNotNull

class SpaceDeletionContractTest {
    @Test
    fun partridgeAndChatCutoverErrorMetadataIsTyped() {
        val notBound = BlueCatbirdPartridgePublishEpochHeadError.PartridgeDeviceNotBound
        val unattested = BlueCatbirdChatRequestLeafRecoveryError.DeviceUnattested
        assertEquals("PartridgeDeviceNotBound", notBound.name)
        assertEquals("DeviceUnattested", unattested.name)
        assertNotNull(unattested.description)
        assertNotEquals(notBound.name, unattested.name)
    }
}
