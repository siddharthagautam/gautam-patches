package app.gautam.patches.snapchat

import app.morphe.patcher.patch.patch
import app.morphe.patcher.patch.resourceFile
import java.security.MessageDigest

// Morphe currently rebuilds the table if no raw resource changes were made.
// Encode the identical opaque RGB value using ARGB8 instead of RGB8 so the
// patcher carries the original table through its raw-resource output path.
// No resource IDs, string names, entries, or color values are changed.
internal val preserveSnapchatResourceTable = patch {
    compatibleWith(snapchatBuild)
    finalize {
        val file = resourceFile("resources.arsc")
        val bytes = file.readBytes()
        val originalHash = "f731ef6a8c461a8597303833e51de540d0c06c4a46732a6cf98520fe11087517"
        val digest = MessageDigest.getInstance("SHA-256").digest(bytes)
        val expected = originalHash.chunked(2).map { it.toInt(16).toByte() }.toByteArray()
        // A palette patch already changes the table and therefore preserves it.
        // Other patches may also have modified the table; leave their bytes alone.
        if (digest.contentEquals(expected)) {
            val offset = 43_421_855
            require(bytes.copyOfRange(offset - 3, offset + 5).contentEquals(
                byteArrayOf(8, 0, 0, 0x1d, 0x12, 0x12, 0x12, 0xff.toByte())
            )) { "Unexpected native opaque color encoding." }
            bytes[offset] = 0x1c
            file.writeBytes(bytes)
        }
    }
}
