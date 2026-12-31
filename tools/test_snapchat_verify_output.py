import copy
from io import BytesIO
import unittest
from unittest.mock import patch
from zipfile import ZipFile
import snapchat_verify_output as verifier

from snapchat_verify_output import (
    CONSTRAINT_LAYOUT, HEIGHT_ATTR, OFFER_TEXT_ID, TEXT_ATTR, VISIBILITY_ATTR,
    WIDTH_ATTR, check_quick_cut, parse_tree, signature_entry,
)


def node(tag, attrs=None, children=None):
    return {"tag": tag, "attrs": attrs or {}, "children": children or []}


@patch.object(verifier, "ACCENT_OFFSETS", (0, 4, 8, 12))
@patch.object(verifier, "OFFSETS", (16, 20, 24))
class PaletteTests(unittest.TestCase):
    original = bytes.fromhex("00fcffff" * 4 + "121212ff" * 3 + "1234")

    def test_each_accent_alone(self):
        for name, pixels in {"Sky": "ffd656", "Mint": "b0e662",
                             "Lavender": "ffabc3", "Peach": "83aaff",
                             "Rose": "cbacff", "Aqua": "f0e960", "Lime": "71efc5"}.items():
            with self.subTest(name=name):
                self.assertEqual(verifier.expected_table(self.original, None, name),
                                 bytes.fromhex((pixels + "ff") * 4) + self.original[16:])

    def test_combined_palette(self):
        self.assertEqual(verifier.expected_table(self.original, "Midnight blue", "Mint"),
                         bytes.fromhex("b0e662ff" * 4 + "20100bff" * 3 + "1234"))

    def test_unchanged_accents(self):
        self.assertEqual(verifier.expected_table(self.original, "Graphite")[:16],
                         self.original[:16])

    def test_changed_alpha_rejected(self):
        with self.assertRaises(ValueError):
            verifier.expected_table(self.original[:3] + bytes(1) + self.original[4:], None, "Sky")

    def test_all_palette_pairs(self):
        for name, pixel in {"OLED black": "000000", "Graphite": "101010",
                            "Midnight blue": "20100b", "Deep slate": "201810",
                            "Dark plum": "1c0f18", "Forest": "131809"}.items():
            for accent in verifier.ACCENTS:
                with self.subTest(name=name, accent=accent):
                    buttons = verifier.expected_table(self.original, None, accent)[:16]
                    self.assertEqual(verifier.expected_table(self.original, name, accent),
                                     buttons + bytes.fromhex((pixel + "ff") * 3 + "1234"))


@patch.object(verifier, "check_resources", lambda path: None)
class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.source = {"resources.arsc": b"table", "lib/arm64-v8a/liba.so": b"native",
                       "lib/armeabi-v7a/liba.so": b"other", "assets/data": b"data",
                       "META-INF/MANIFEST.MF": b"original"}
        self.output = dict(self.source)
        del self.output["lib/armeabi-v7a/liba.so"]
        self.output.update({"META-INF/MANIFEST.MF": b"new", "META-INF/CERT.RSA": b"sig"})

    @staticmethod
    def archive(entries):
        buf = BytesIO()
        with ZipFile(buf, "w") as apk:
            for name, data in entries.items():
                apk.writestr(name, data)
        return buf

    def verify(self, arm64=True, resigned=True):
        verifier.check_archives(self.archive(self.source), self.archive(self.output),
                                None, False, arm64_only=arm64, resigned=resigned)

    def test_resigned_arm64(self):
        self.verify()
        with self.assertRaisesRegex(ValueError, "removed"):
            self.verify(False)

    def test_signature_replacement_requires_opt_in(self):
        with self.assertRaisesRegex(ValueError, "added"):
            self.verify(resigned=False)

    def test_retained_other_abi(self):
        self.output["lib/armeabi-v7a/liba.so"] = b"other"
        with self.assertRaisesRegex(ValueError, "stripped"):
            self.verify()

    def test_resigned_source_stamp(self):
        self.source["stamp-cert-sha256"] = bytes(32)
        self.verify()
        self.source["stamp-cert-sha256"] = bytes(33)
        with self.assertRaisesRegex(ValueError, "removed"):
            self.verify()

    def test_keep_arm64(self):
        self.output["lib/arm64-v8a/liba.so"] = b"changed"
        with self.assertRaisesRegex(ValueError, "change"):
            self.verify()
        del self.output["lib/arm64-v8a/liba.so"]
        with self.assertRaisesRegex(ValueError, "removed"):
            self.verify()

    def test_reject_non_signature_additions(self):
        for name in ("META-INF/services/extra.RSA", "classes2.dex", "assets/data.SF"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "added"):
                self.output[name] = b"unexpected"
                try:
                    self.verify()
                finally:
                    del self.output[name]


class PreservationTests(unittest.TestCase):
    def test_only_color_type_changes(self):
        original = bytearray(43_421_864)
        original[43_421_852:43_421_860] = bytes.fromhex("0800001d121212ff")
        actual = verifier.expected_table(original, None, preserve=True)
        self.assertEqual(actual[43_421_852:43_421_860], bytes.fromhex("0800001c121212ff"))
        actual[43_421_855] = 0x1d
        self.assertEqual(actual, original)

    def test_reject_unknown_encoding(self):
        with self.assertRaises(ValueError):
            verifier.expected_table(bytes(8), None, preserve=True)


class OutputVerificationTests(unittest.TestCase):
    def setUp(self):
        self.offer = node("FrameLayout", children=[
            node("TextView", {TEXT_ATTR: OFFER_TEXT_ID})])
        self.original = node(CONSTRAINT_LAYOUT, children=[node("ImageView"), self.offer])
        self.patched = copy.deepcopy(self.original)
        self.patched["children"][1] = node(CONSTRAINT_LAYOUT, {
            VISIBILITY_ATTR: "2", WIDTH_ATTR: "-2", HEIGHT_ATTR: "-2",
        }, [copy.deepcopy(self.offer)])

    def test_expected_wrapper(self):
        check_quick_cut(self.original, self.patched)

    def test_wrong_visibility(self):
        self.patched["children"][1]["attrs"][VISIBILITY_ATTR] = "0"
        with self.assertRaisesRegex(ValueError, "hidden wrapper"):
            check_quick_cut(self.original, self.patched)

    def test_existing_child_changed(self):
        self.patched["children"][0]["attrs"]["unrelated"] = "changed"
        with self.assertRaisesRegex(ValueError, "unrelated layout"):
            check_quick_cut(self.original, self.patched)

    def test_ambiguous_original(self):
        self.original["children"].append(copy.deepcopy(self.offer))
        with self.assertRaisesRegex(ValueError, "one original"):
            check_quick_cut(self.original, self.patched)

    def test_numeric_attribute_names_normalized(self):
        a = parse_tree("E: View (line=1)\n  A: app:someAttr(0x7f040001)=2\n")
        b = parse_tree("E: View (line=0)\n  A: app:attr_0x7f040001(0x7f040001)=2\n")
        self.assertEqual(a, b)

    def test_only_signature_entries_exempt(self):
        self.assertTrue(signature_entry("META-INF/BNDLTOOL.RSA"))
        self.assertTrue(signature_entry("META-INF/MANIFEST.MF"))
        self.assertFalse(signature_entry("META-INF/services/example"))
        self.assertFalse(signature_entry("assets/test.RSA"))


class ManifestVerificationTests(unittest.TestCase):
    def setUp(self):
        self.entry = node("uses-permission", {"0x01010003": '"android.permission.ACCESS_MEDIA_LOCATION"'})
        self.camera = node("uses-permission", {"0x01010003": '"android.permission.CAMERA"'})
        self.source = node("manifest", children=[self.entry, self.camera])
        self.expected = node("manifest", children=[self.camera])

    def test_only_requested_removal(self):
        verifier.check_manifest(self.source, self.expected, ["media-location"])

    def test_unrelated_removal(self):
        with self.assertRaises(ValueError):
            verifier.check_manifest(self.source, node("manifest"), ["media-location"])

    def test_duplicate_input(self):
        self.source["children"].append(self.entry)
        with self.assertRaises(ValueError):
            verifier.check_manifest(self.source, self.expected, ["media-location"])

    def test_unapplied_selection(self):
        with self.assertRaises(ValueError):
            verifier.check_manifest(self.source, self.source, ["media-location"])

    def test_missing_share_targets(self):
        with self.assertRaises(ValueError):
            verifier.check_manifest(self.source, self.source, ["direct-share"])

    def test_namespace_does_not_nest_siblings(self):
        root = parse_tree("E: manifest\n  E: meta-data\n  N: android=uri\n    E: application")
        self.assertEqual([n["tag"] for n in root["children"]], ["meta-data", "application"])


if __name__ == "__main__":
    unittest.main()
