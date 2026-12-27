package blue.catbird.petrel.generated

import kotlin.test.Test
import kotlin.test.assertEquals

class DeviceApprovalContractTest {
    @Test
    fun approvalAndEnrollmentShareTheDeviceLimitError() {
        val name = BlueCatbirdChatApproveDeviceError.DeviceLimitReached.name
        assertEquals("DeviceLimitReached", name)
        assertEquals(BlueCatbirdChatEnrollDeviceError.DeviceLimitReached.name, name)
    }
}
