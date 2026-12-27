package app.gautam.patches.snapchat

import app.morphe.patcher.patch.ApkFileType
import app.morphe.patcher.patch.AppTarget
import app.morphe.patcher.patch.Compatibility
import app.morphe.patcher.patch.patch
import app.morphe.patcher.patch.resourceFile
import app.morphe.patcher.patch.stringOption
import java.security.MessageDigest

private const val TABLE_SHA256 = "f731ef6a8c461a8597303833e51de540d0c06c4a46732a6cf98520fe11087517"
private val darkColorOffsets = intArrayOf(
    43_421_856, // color 0x7f06023f, the dark palette's native background
    63_036_820, // style 0x7f140434, attribute 0x7f040292
    63_038_856, // style 0x7f14047b, attribute 0x7f040292
)

internal val snapchatBuild = Compatibility(
    packageName = "com.snapchat.android",
    name = "Snapchat",
    apkFileType = ApkFileType.APK,
    signatures = setOf("2f1caafca1ed30d0b4e38863eefabea0e815711fa4cf79b822519a8259d95a58"),
    targets = listOf(AppTarget(version = "14.35.1.0", versionCode = 332472)),
)

private val darkPresets = linkedMapOf(
    "OLED black" to 0x000000,
    "Graphite" to 0x101010,
    "Midnight blue" to 0x0B1020,
    "Deep slate" to 0x101820,
)

internal fun applyOledColors(table: ByteArray, rgb: Int = 0x000000) {
    require(rgb in 0..0xFFFFFF) { "Expected an opaque RGB color." }
    val digest = MessageDigest.getInstance("SHA-256").digest(table)
    val expected = TABLE_SHA256.chunked(2).map { it.toInt(16).toByte() }.toByteArray()
    require(digest.contentEquals(expected)) { "The resource table does not match the supported Snapchat build." }
    for (offset in darkColorOffsets) {
        require(offset >= 0 && offset <= table.size - 4) {
            "Native dark background offset is outside the resource table."
        }
        require((0 until 3).all { table[offset + it] == 0x12.toByte() } && table[offset + 3] == 0xff.toByte()) {
            "The expected opaque dark background is missing at offset $offset."
        }
    }
    for (offset in darkColorOffsets) {
        // The resource table stores ARGB colors as little-endian B, G, R, A.
        table[offset] = (rgb and 0xff).toByte()
        table[offset + 1] = ((rgb ushr 8) and 0xff).toByte()
        table[offset + 2] = ((rgb ushr 16) and 0xff).toByte()
        // Keep the validated 0xff alpha byte unchanged.
    }
}

@Suppress("unused")
val oledBackground = patch(
    name = "OLED black native backgrounds",
    description = "Choose pure black or a dark color preset for three native dark-theme backgrounds in Snapchat 14.35.1.0.",
) {
    compatibleWith(snapchatBuild)
    val background by stringOption(
        key = "snapchatDarkBackground",
        title = "Dark background",
        default = "OLED black",
        values = darkPresets.keys.associateWith { it },
        required = true,
    )
    execute {
        val resourceTable = resourceFile("resources.arsc")
        val bytes = resourceTable.readBytes()
        applyOledColors(bytes, darkPresets.getValue(requireNotNull(background)))
        resourceTable.writeBytes(bytes)
    }
}
