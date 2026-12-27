package app.gautam.patches.snapchat

import app.morphe.patcher.patch.rawResourcePatch
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.security.MessageDigest

private const val QUICK_CUT_LAYOUT_SHA256 = "08098df83f54d7a1a090a8ecdfcc7064ed7fcc954da49c40cd2f0e44ba37eaaa"

// Exact offsets for the single supported binary Android XML resource.
// Keep the original string pool, resource IDs, and all existing elements unchanged.
internal fun hideQuickCutOffer(layout: ByteArray): ByteArray {
    val expected = QUICK_CUT_LAYOUT_SHA256.chunked(2).map { it.toInt(16).toByte() }.toByteArray()
    require(MessageDigest.getInstance("SHA-256").digest(layout).contentEquals(expected)) {
        "Quick Cut layout does not match the supported Snapchat APK."
    }
    val rootStart = 0x66c
    val offerStart = 0xe10
    val offerEnd = 0x1040
    val rootEnd = 0x1eb4
    val offerText = 0xee8
    val nodeHeaderSize = 36
    val attributeSize = 20
    // Build an extra ConstraintLayout start tag from the existing root header.
    // Reuse the original visibility=gone and wrap_content attributes.
    val header = layout.copyOfRange(rootStart, rootStart + nodeHeaderSize)
    ByteBuffer.wrap(header).order(ByteOrder.LITTLE_ENDIAN).apply {
        putInt(4, nodeHeaderSize + 3 * attributeSize)
        putShort(28, 3.toShort())
        putShort(30, 0.toShort()) // id index
        putShort(32, 0.toShort()) // class index
        putShort(34, 0.toShort()) // style index
    }
    val visibility = layout.copyOfRange(offerStart + nodeHeaderSize + attributeSize,
        offerStart + nodeHeaderSize + 2 * attributeSize)
    val dimensions = layout.copyOfRange(offerText + nodeHeaderSize + 8 * attributeSize,
        offerText + nodeHeaderSize + 10 * attributeSize)
    val wrapperEnd = layout.copyOfRange(rootEnd, rootEnd + 24)
    val patched = layout.copyOfRange(0, offerStart) + header + visibility + dimensions +
        layout.copyOfRange(offerStart, offerEnd) + wrapperEnd +
        layout.copyOfRange(offerEnd, layout.size)
    ByteBuffer.wrap(patched).order(ByteOrder.LITTLE_ENDIAN).putInt(4, patched.size)
    return patched
}

@Suppress("unused")
val hideQuickCutLensOffer = rawResourcePatch(
    name = "Hide the Quick Cut Lens+ offer",
    description = "Hide the Get Lens+ button on the Quick Cut editor screen.",
) {
    compatibleWith(snapchatBuild)
    execute {
        val layout = get("res/PL2.xml")
        layout.writeBytes(hideQuickCutOffer(layout.readBytes()))
    }
}
