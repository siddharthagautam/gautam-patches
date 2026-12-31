package app.gautam.patches.snapchat

import app.morphe.patcher.patch.patch
import app.morphe.patcher.patch.resourceFile

// Morphe currently rebuilds the table if no raw resource changes were made.
// Encode the identical opaque RGB value using ARGB8 instead of RGB8 so the
// patcher carries the original table through its raw-resource output path.
// No resource IDs, string names, entries, or color values are changed.
internal val preserveSnapchatResourceTable = patch {
    compatibleWith(snapchatBuild)
    finalize {
        val file = resourceFile("resources.arsc")
        val bytes = file.readBytes()
        val profile = verifiedProfile(bytes)
        if (bytes[profile.dark.first()] == 0x12.toByte() &&
            bytes[profile.accent.first()] == 0.toByte() &&
            bytes[profile.accent.first() + 1] == 0xfc.toByte()) {
            val offset = profile.dark.first() - 1
            require(bytes.copyOfRange(offset - 3, offset + 5).contentEquals(
                byteArrayOf(8, 0, 0, 0x1d, 0x12, 0x12, 0x12, 0xff.toByte())
            )) { "Unexpected native opaque color encoding." }
            bytes[offset] = 0x1c
            file.writeBytes(bytes)
        }
    }
}
