package app.gautam.patches.snapchat

import java.util.zip.ZipFile

// Compile alongside Palette.kt. Input is an original standalone APK or a full Morphe merge.
fun main(args: Array<String>) {
    require(args.isNotEmpty())
    for (path in args) {
        val original = ZipFile(path).use { zip ->
            zip.getInputStream(zip.getEntry("resources.arsc")).readBytes()
        }
        val profile = verifiedProfile(original)
        for (dark in darkPresets.values) for (accent in accentPresets.values) {
            val expected = original.copyOf()
            for ((offsets, rgb) in listOf(profile.dark to dark, profile.accent to accent)) {
                for (offset in offsets) {
                    for (i in 0..2) expected[offset + i] = (rgb ushr (i * 8)).toByte()
                    check(expected[offset + 3] == 0xff.toByte())
                }
            }
            for (first in listOf(false, true)) {
                val actual = original.copyOf()
                for (isAccent in listOf(first, !first)) {
                    if (isAccent) applyPalette(actual, accent, true) else applyOledColors(actual, dark)
                }
                check(actual.contentEquals(expected))
            }
        }
        for (i in listOf(0, profile.dark.last() + 3, profile.accent.last(), original.lastIndex)) {
            val bad = original.copyOf()
            bad[i] = bad[i].inc()
            val before = bad.copyOf()
            check(runCatching { applyOledColors(bad) }.isFailure && bad.contentEquals(before))
        }
        println("Verified both orders and corruption rejection for " + profile.hash)
    }
}
