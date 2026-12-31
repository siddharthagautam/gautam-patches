package app.gautam.patches.snapchat

import java.security.MessageDigest

internal class TableProfile(
    val hash: String, val dark: IntArray, val accent: IntArray, val quickCut: String,
)

// Full-table fingerprints only. Split selection and merger path normalization affect offsets.
// 14.37 dark: color 0x7f060239 and attr 0x7f040295 in styles 0x7f14043f/486.
// Enabled accent attr 0x7f040285 also occurs in 0x7f140441/488. Disabled colors stay intact.
internal fun tableProfile(size: Int): TableProfile = when (size) {
    63_154_396 -> TableProfile(
        "f731ef6a8c461a8597303833e51de540d0c06c4a46732a6cf98520fe11087517",
        intArrayOf(43_421_856, 63_036_820, 63_038_856),
        intArrayOf(63_036_652, 63_037_352, 63_038_688, 63_039_352), "res/PL2.xml",
    )
    35_728_544 -> TableProfile(
        "0328d007396e6f59597c14d6edb39eccd09b1a3b18576c3241faa3aaea95c675",
        intArrayOf(22_594_760, 35_610_256, 35_612_484),
        intArrayOf(35_610_064, 35_610_860, 35_612_292, 35_613_052), "res/PL2.xml",
    )
    35_834_008 -> TableProfile(
        "5dc879e636f7218816e502fe6b85e690081dc6f8fa86993904400497fe9d8d65",
        intArrayOf(22_700_224, 35_715_720, 35_717_948),
        intArrayOf(35_715_528, 35_716_324, 35_717_756, 35_718_516), "res/layout/PL2.xml",
    )
    else -> error("Unverified Snapchat resource table. Use the exact supported original and full split set.")
}

internal val darkPresets = linkedMapOf(
    "OLED black" to 0x000000,
    "Graphite" to 0x101010,
    "Midnight blue" to 0x0B1020,
    "Deep slate" to 0x101820,
    "Dark plum" to 0x180F1C,
    "Forest" to 0x091813,
)

internal val accentPresets = linkedMapOf(
    "Sky" to 0x56D6FF,
    "Mint" to 0x62E6B0,
    "Lavender" to 0xC3ABFF,
    "Peach" to 0xFFAA83,
    "Rose" to 0xFFACCB,
    "Aqua" to 0x60E9F0,
    "Lime" to 0xC5EF71,
)

private fun rgbBytes(rgb: Int) = byteArrayOf(rgb.toByte(), (rgb ushr 8).toByte(), (rgb ushr 16).toByte())

// Validate both groups before writing. A companion patch may already have run.
// Hash the original RGB values in place of recognized presets, retaining all alpha bytes.
internal fun verifiedProfile(table: ByteArray): TableProfile {
    val profile = tableProfile(table.size)
    val hash = MessageDigest.getInstance("SHA-256")
    val replacements = sortedMapOf<Int, ByteArray>()
    fun normalize(offsets: IntArray, presets: Collection<Int>, original: Int) {
        val actual = table.copyOfRange(offsets.first(), offsets.first() + 3)
        require((presets + original).any { actual.contentEquals(rgbBytes(it)) }) {
            "Unrecognized Snapchat palette."
        }
        for (offset in offsets) {
            require(table.copyOfRange(offset, offset + 3).contentEquals(actual)) {
                "Inconsistent Snapchat palette."
            }
            replacements[offset] = rgbBytes(original)
        }
    }
    normalize(profile.dark, darkPresets.values, 0x121212)
    normalize(profile.accent, accentPresets.values, 0xFFFC00)
    var cursor = 0
    for ((offset, bytes) in replacements) {
        hash.update(table, cursor, offset - cursor)
        hash.update(bytes)
        cursor = offset + 3
    }
    hash.update(table, cursor, table.size - cursor)
    val expected = profile.hash.chunked(2).map { it.toInt(16).toByte() }.toByteArray()
    require(hash.digest().contentEquals(expected)) { "Unsupported Snapchat resource table." }
    return profile
}

internal fun applyPalette(table: ByteArray, rgb: Int, accent: Boolean) {
    require(rgb in (if (accent) accentPresets else darkPresets).values)
    val profile = verifiedProfile(table)
    val targets = if (accent) profile.accent else profile.dark
    for (offset in targets) rgbBytes(rgb).copyInto(table, offset)
}

internal fun applyOledColors(table: ByteArray, rgb: Int = 0x000000) =
    applyPalette(table, rgb, accent = false)
