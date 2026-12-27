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

// helios_button_accent_background.xml uses attr 0x7f040284 when enabled.
// The disabled state (0x7f040288) and black foreground (0x7f04029e) stay intact.
private val accentOffsets = intArrayOf(63_036_652, 63_037_352, 63_038_688, 63_039_352)
private val accentPresets = linkedMapOf(
    "Sky" to 0x56D6FF,
    "Mint" to 0x62E6B0,
    "Lavender" to 0xC3ABFF,
    "Peach" to 0xFFAA83,
)

private fun rgbBytes(rgb: Int) = byteArrayOf(rgb.toByte(), (rgb ushr 8).toByte(), (rgb ushr 16).toByte())

// Either patch can run first. Normalize only a complete, recognized companion
// preset in the digest stream. Never mutate the companion bytes or the alpha.
private fun applyPalette(table: ByteArray, rgb: Int, accent: Boolean) {
    val companionOffsets = if (accent) darkColorOffsets else accentOffsets
    val companionColors = if (accent) darkPresets.values else accentPresets.values
    val original = if (accent) 0x121212 else 0xFFFC00
    require(table.size == 63_154_396) { "Unexpected Snapchat resource table size." }
    val actual = table.copyOfRange(companionOffsets.first(), companionOffsets.first() + 3)
    require((companionColors + original).any { actual.contentEquals(rgbBytes(it)) }) {
        "Unrecognized Snapchat companion color."
    }
    val hash = MessageDigest.getInstance("SHA-256")
    var cursor = 0
    for (offset in companionOffsets) {
        require(table.copyOfRange(offset, offset + 3).contentEquals(actual)) {
            "Inconsistent Snapchat companion colors."
        }
        hash.update(table, cursor, offset - cursor)
        hash.update(rgbBytes(original))
        cursor = offset + 3
    }
    hash.update(table, cursor, table.size - cursor)
    val expected = TABLE_SHA256.chunked(2).map { it.toInt(16).toByte() }.toByteArray()
    require(hash.digest().contentEquals(expected)) { "Unsupported Snapchat resource table." }
    val targets = if (accent) accentOffsets else darkColorOffsets
    for (offset in targets) rgbBytes(rgb).copyInto(table, offset)
}

internal fun applyOledColors(table: ByteArray, rgb: Int = 0x000000) {
    require(rgb in darkPresets.values) { "Unknown background preset." }
    applyPalette(table, rgb, accent = false)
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

@Suppress("unused")
val snapchatButtonAccent = patch(
    name = "Custom button accent colors",
    description = "Choose Sky, Mint, Lavender or Peach for native accent buttons in light and dark themes. Leave off for Snapchat yellow.",
    default = false,
) {
    compatibleWith(snapchatBuild)
    val color by stringOption(
        key = "snapchatButtonAccent",
        title = "Button accent",
        default = "Sky",
        values = accentPresets.keys.associateWith { it },
        required = true,
    )
    execute {
        val file = resourceFile("resources.arsc")
        val bytes = file.readBytes()
        applyPalette(bytes, accentPresets.getValue(requireNotNull(color)), accent = true)
        file.writeBytes(bytes)
    }
}
