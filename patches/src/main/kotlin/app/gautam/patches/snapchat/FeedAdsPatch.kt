package app.gautam.patches.snapchat

import app.morphe.patcher.extensions.InstructionExtensions.addInstructions
import app.morphe.patcher.patch.mutableClassDefBy
import app.morphe.patcher.patch.patch
import com.android.tools.smali.dexlib2.Opcode
import com.android.tools.smali.dexlib2.iface.instruction.OneRegisterInstruction
import com.android.tools.smali.dexlib2.iface.instruction.ReferenceInstruction
import com.android.tools.smali.dexlib2.iface.reference.MethodReference
import com.android.tools.smali.dexlib2.iface.reference.StringReference

@Suppress("unused")
val reduceFixedSlotAds = patch(
    name = "Reduce fixed-slot feed ads",
    description = "Experimental. Use the no-ad branch in Snapchat's local fixed-slot feed insertion logic. Other placements, including Chat, may remain.",
    default = false,
) {
    compatibleWith(snapchatBuild)
    execute {
        // Exact 14.35.1.0 class and method, independently inspected from the supported APK.
        // Keep the original gate evaluation, changing only its two local consumer results.
        val owner = mutableClassDefBy("Lcd0;")
        val method = owner.methods.single {
            it.name == "a" && it.returnType == "Lo5s;" &&
                it.parameterTypes.map { type -> type.toString() } == listOf("Llii0;", "Ltg0;", "Ltg0;")
        }
        val impl = requireNotNull(method.implementation)
        val code = impl.instructions
        require(impl.registerCount == 29)
        val strings = code.mapNotNull {
            ((it as? ReferenceInstruction)?.reference as? StringReference)?.string
        }
        require("FixedSlotAdInsertionDataSourceV2" in strings && "SPOTLIGHT_FEED" in strings) {
            "Fixed-slot feed fingerprint differs."
        }
        val calls = code.indices.filter { index ->
            val insn = code[index]
            val ref = (insn as? ReferenceInstruction)?.reference as? MethodReference
            insn.opcode == Opcode.INVOKE_VIRTUAL && ref?.definingClass == "Lnn0;" &&
                ref.name == "b" && ref.returnType == "Z" &&
                ref.parameterTypes.map { it.toString() } == listOf("Ltg0;", "Lfxi;")
        }
        require(calls == listOf(82, 94)) { "Unexpected fixed-slot ad gate calls." }
        val registers = listOf(5, 4)
        for ((i, index) in calls.withIndex()) {
            val result = code[index + 1]
            val branch = code[index + 2]
            require(result.opcode == Opcode.MOVE_RESULT && branch.opcode == Opcode.IF_NEZ &&
                (result as? OneRegisterInstruction)?.registerA == registers[i] &&
                (branch as? OneRegisterInstruction)?.registerA == registers[i]) {
                "Unexpected fixed-slot gate consumer."
            }
        }
        // Apply from the end to retain the validated original indices.
        for (i in calls.indices.reversed()) {
            method.addInstructions(calls[i] + 2, "const/4 v${registers[i]}, 0x0")
        }
    }
}
