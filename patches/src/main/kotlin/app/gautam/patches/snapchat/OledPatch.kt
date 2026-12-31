package app.gautam.patches.snapchat

import app.morphe.patcher.patch.ApkFileType
import app.morphe.patcher.patch.AppTarget
import app.morphe.patcher.patch.Compatibility
import app.morphe.patcher.patch.patch
import app.morphe.patcher.patch.resourceFile
import app.morphe.patcher.patch.stringOption

internal const val SNAP_1437 = "14.37.0.56"
private val bundleTarget = AppTarget(
    version = SNAP_1437, versionCode = 335872, isExperimental = true,
    description = "Experimental. Original APKM with all 30 splits. Device-specific merges may be unsupported.",
)

internal val snapchatBuild = Compatibility(
    packageName = "com.snapchat.android",
    name = "Snapchat",
    apkFileType = ApkFileType.APK,
    signatures = setOf("2f1caafca1ed30d0b4e38863eefabea0e815711fa4cf79b822519a8259d95a58"),
    targets = listOf(AppTarget(version = "14.35.1.0", versionCode = 332472), bundleTarget),
)

internal val snapchatBundle = Compatibility(
    packageName = "com.snapchat.android",
    name = "Snapchat",
    apkFileType = ApkFileType.APKM_REQUIRED,
    signatures = snapchatBuild.signatures,
    targets = listOf(bundleTarget),
)

@Suppress("unused")
val oledBackground = patch(
    name = "OLED black native backgrounds",
    description = "Choose pure black or a dark color preset for three native dark-theme backgrounds in Snapchat.",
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
    description = "Choose a color for native accent buttons in light and dark themes. Leave off for Snapchat yellow.",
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
