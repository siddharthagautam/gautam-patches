package app.gautam.patches.snapchat

import app.morphe.patcher.patch.patch
import app.morphe.patcher.patch.resourceXml
import app.morphe.patcher.patch.resourceFile

@Suppress("unused")
val hideQuickCutLensOffer = patch(
    name = "Hide the Quick Cut Lens+ offer",
    description = "Hide the Get Lens+ button on the Quick Cut editor screen.",
) {
    compatibleWith(snapchatBuild)
    execute {
        resourceXml("res/PL2.xml").use { layout ->
            val root = layout.root
            require(root.tag == "androidx.constraintlayout.widget.ConstraintLayout") {
                "Quick Cut has an unexpected root layout."
            }
            val containers = root.children
            val matches = containers.withIndex().filter { (_, node) ->
                node.tag == "FrameLayout" && node.children.singleOrNull()
                    ?.attribute("android:text") == "@string/quick_cut_get_lens_plus"
            }
            require(matches.size == 1) {
                "Expected exactly one Quick Cut Lens+ offer; found ${matches.size}."
            }
            val index = matches.single().index
            val offer = containers[index]
            // Keep the original view and ID for the editor. Runtime visibility changes
            // to the offer cannot make it visible inside a hidden parent.
            val hidden = root.insertChild(index, root.tag) {
                setAttribute("android:layout_width", "wrap_content")
                setAttribute("android:layout_height", "wrap_content")
                setAttribute("android:visibility", "gone")
            }
            hidden.appendCopy(offer)
            offer.remove()
        }
        // Only the layout is changed. Preserve the current binary resource table
        // instead of letting a resource-only rebuild rename obfuscated entries.
        // If the OLED patch runs first, keep its already-modified table intact.
        val table = resourceFile("resources.arsc")
        table.writeBytes(table.readBytes())
    }
}
