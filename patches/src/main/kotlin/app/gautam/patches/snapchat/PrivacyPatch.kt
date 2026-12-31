package app.gautam.patches.snapchat

import app.morphe.patcher.patch.packageMetadata
import app.morphe.patcher.patch.patch
import app.morphe.patcher.patch.resourceXml

private fun permissionPatch(title: String, summary: String, vararg permissions: String, bundleOnly: Boolean = false) =
    patch(name = title, description = summary, default = false) {
        compatibleWith(if (bundleOnly) snapchatBundle else snapchatBuild)
        dependsOn(preserveSnapchatResourceTable)
        execute {
            resourceXml("AndroidManifest.xml").use { manifest ->
                val declarations = manifest.root.children.filter {
                    (it.tag == "uses-permission" || it.tag == "uses-permission-sdk-23") &&
                        permissions.any { name -> name == it.attribute("android:name") }
                }
                require(declarations.map { it.attribute("android:name") }.groupingBy { it }.eachCount() ==
                    permissions.toList().groupingBy { it }.eachCount()) {
                    "Unexpected permission declarations for $title."
                }
                declarations.forEach { it.remove() }
            }
        }
    }

@Suppress("unused")
val adIdentifiers = permissionPatch(
    "Remove advertising ID permissions",
    "Remove Google Play and Android AdServices advertising ID permissions. Ads and other identifiers can remain.",
    "com.google.android.gms.permission.AD_ID",
    "android.permission.ACCESS_ADSERVICES_AD_ID",
)

@Suppress("unused")
val attribution = permissionPatch(
    "Remove AdServices attribution permission",
    "Remove Snapchat's Android AdServices attribution permission. This does not hide ads.",
    "android.permission.ACCESS_ADSERVICES_ATTRIBUTION",
)

@Suppress("unused")
val contactAccess = permissionPatch(
    "Remove address book permissions",
    "Remove contact read, write and profile permissions. Contact syncing and friend suggestions may stop working.",
    "android.permission.READ_CONTACTS",
    "android.permission.READ_CONTACTS", // Also declared as uses-permission-sdk-23.
    "android.permission.WRITE_CONTACTS",
    "android.permission.READ_PROFILE",
)

@Suppress("unused")
val backgroundLocation = permissionPatch(
    "Remove background location permission",
    "Keep foreground location permissions. Background location sharing and Snap Map updates may be limited.",
    "android.permission.ACCESS_BACKGROUND_LOCATION",
)

@Suppress("unused")
val mediaLocation = permissionPatch(
    "Remove media location permission",
    "Remove the permission for unredacted location metadata from shared media. Does not strip metadata from files.",
    "android.permission.ACCESS_MEDIA_LOCATION",
)

@Suppress("unused")
val directShare = patch(
    name = "Hide Snapchat Direct Share suggestions",
    description = "Remove Snapchat's photo, video and text contact targets from Android sharing metadata. Keep regular Share intents. Cached suggestions may remain.",
    default = false,
) {
    compatibleWith(snapchatBuild)
    dependsOn(preserveSnapchatResourceTable)
    execute {
        resourceXml("AndroidManifest.xml").use { manifest ->
            val app = manifest.root.children.single { it.tag == "application" }
            val metadata = app.children.filter { it.tag == "activity" || it.tag == "activity-alias" }
                .flatMap { it.children }.filter { it.tag == "meta-data" }
            // On both targets the shortcuts resource contains only three share-target entries.
            val shortcuts = metadata.filter { it.attribute("android:name") == "android.app.shortcuts" }
            val chooser = metadata.single {
                it.attribute("android:name") == "android.service.chooser.chooser_target_service"
            }
            val expected = if (packageMetadata.versionName == SNAP_1437) 309 else 302
            require(shortcuts.size == expected &&
                shortcuts.map { it.attribute("android:resource") }.distinct().size == 1 &&
                chooser.attribute("android:value") == "com.snap.shortcuts.list.SnapChooserTargetService") {
                "Unexpected Direct Share metadata."
            }
            shortcuts.forEach { it.remove() }
            chooser.remove()
        }
    }
}

@Suppress("unused")
val promotedNotifications = permissionPatch(
    "Remove promoted notification permission",
    "Opt out of promoted ongoing notifications. Live updates may lose prominence.",
    "android.permission.POST_PROMOTED_NOTIFICATIONS",
    bundleOnly = true,
)

@Suppress("unused")
val fullScreenAlerts = permissionPatch(
    "Remove full-screen notification permission",
    "Prevent full-screen notification intents. Incoming calls may no longer open over the lock screen.",
    "android.permission.USE_FULL_SCREEN_INTENT",
    bundleOnly = true,
)
