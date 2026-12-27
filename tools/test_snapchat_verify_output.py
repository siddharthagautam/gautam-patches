import copy
import unittest

from snapchat_verify_output import (
    CONSTRAINT_LAYOUT, HEIGHT_ATTR, OFFER_TEXT_ID, TEXT_ATTR, VISIBILITY_ATTR,
    WIDTH_ATTR, check_quick_cut, parse_tree, signature_entry,
)


def node(tag, attrs=None, children=None):
    return {"tag": tag, "attrs": attrs or {}, "children": children or []}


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


if __name__ == "__main__":
    unittest.main()
