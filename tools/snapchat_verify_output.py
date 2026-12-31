#!/usr/bin/env python3
"""Verify Snapchat patch payloads against the original APK.

This does not patch, sign or install any APK. For the original signer and
package validation, run snapchat_preflight.py separately before patching.
"""
import argparse
from typing import NamedTuple
import re
import shutil
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile, BadZipFile

from snapchat_preflight import OFFSETS, QUICK_CUT, check_resources

PRESETS = {"OLED black": 0x000000, "Graphite": 0x101010,
           "Midnight blue": 0x0B1020, "Deep slate": 0x101820,
           "Dark plum": 0x180F1C, "Forest": 0x091813}
ACCENTS = {"Sky": 0x56D6FF, "Mint": 0x62E6B0,
           "Lavender": 0xC3ABFF, "Peach": 0xFFAA83,
           "Rose": 0xFFACCB, "Aqua": 0x60E9F0, "Lime": 0xC5EF71}
ACCENT_OFFSETS = (63_036_652, 63_037_352, 63_038_688, 63_039_352)
OFFER_TEXT_ID = "@0x7f133938"
TEXT_ATTR = "0x0101014f"
VISIBILITY_ATTR = "0x010100dc"
WIDTH_ATTR = "0x010100f4"
HEIGHT_ATTR = "0x010100f5"
CONSTRAINT_LAYOUT = "androidx.constraintlayout.widget.ConstraintLayout"


class Merge(NamedTuple):
    digest: str
    dark: tuple
    accents: tuple
    layout: str


# Use the verified unpatched full merge for comparisons, never an individual split.
MERGES = {
    "raw": Merge("0328d007396e6f59597c14d6edb39eccd09b1a3b18576c3241faa3aaea95c675",
                 (22594760, 35610256, 35612484), (35610064, 35610860, 35612292, 35613052),
                 "res/PL2.xml"),
    "normalized": Merge("5dc879e636f7218816e502fe6b85e690081dc6f8fa86993904400497fe9d8d65",
                        (22700224, 35715720, 35717948), (35715528, 35716324, 35717756, 35718516),
                        "res/layout/PL2.xml"),
}


def dump_xml(aapt, apk, member):
    result = subprocess.run([aapt, "dump", "xmltree", str(apk), "--file", member],
                            capture_output=True, text=True, timeout=120, check=True)
    return result.stdout


def parse_tree(text):
    """Normalize aapt2 XML output by numeric attribute ID, not obfuscated names."""
    stack, roots = [], []
    for line in text.splitlines():
        indent = len(line) - len(line.lstrip())
        body = line.strip()
        if body.startswith("N: "):
            while stack and stack[-1][0] >= indent:
                stack.pop()
        if body.startswith("E: "):
            node = {"tag": re.sub(r" \(line=\d+\)$", "", body[3:]),
                    "attrs": {}, "children": []}
            while stack and stack[-1][0] >= indent:
                stack.pop()
            (stack[-1][1]["children"] if stack else roots).append(node)
            stack.append((indent, node))
        elif body.startswith("A: "):
            if not stack:
                raise ValueError("Attribute outside an XML element")
            key, sep, value = body[3:].partition("=")
            if not sep:
                raise ValueError("Unexpected aapt2 attribute format")
            match = re.search(r"\((0x[0-9a-fA-F]+)\)$", key)
            key = match[1].lower() if match else key
            attrs = stack[-1][1]["attrs"]
            if key in attrs:
                raise ValueError("Duplicate XML attribute")
            attrs[key] = value
    if len(roots) != 1:
        raise ValueError("Expected one XML root")
    return roots[0]


def offer_node(node, text_id):
    children = node["children"]
    return (node["tag"] == "FrameLayout" and len(children) == 1
            and children[0]["attrs"].get(TEXT_ATTR) == text_id)


def check_quick_cut(original, patched, text_id=OFFER_TEXT_ID):
    if original["tag"] != CONSTRAINT_LAYOUT or patched["tag"] != CONSTRAINT_LAYOUT:
        raise ValueError("Unexpected Quick Cut layout root")
    indices = [i for i, node in enumerate(original["children"]) if offer_node(node, text_id)]
    if len(indices) != 1:
        raise ValueError("Expected one original Quick Cut offer")
    index = indices[0]
    if len(original["children"]) != len(patched["children"]):
        raise ValueError("Unexpected change to Quick Cut siblings")
    wrapper = patched["children"][index]
    if (wrapper["tag"] != CONSTRAINT_LAYOUT
            or wrapper["attrs"] != {VISIBILITY_ATTR: "2", WIDTH_ATTR: "-2", HEIGHT_ATTR: "-2"}
            or len(wrapper["children"]) != 1):
        raise ValueError("Expected a single hidden wrapper")
    patched["children"][index] = wrapper["children"][0]
    if original != patched:
        raise ValueError("Quick Cut has unrelated layout changes")


def expected_table(original, preset, accent=None, preserve=False, merge=None):
    table = bytearray(original)
    if preset is not None:
        rgb = PRESETS[preset].to_bytes(3, "little")
        for offset in (merge.dark if merge else OFFSETS):
            table[offset:offset + 3] = rgb
    if accent is not None:
        rgb = ACCENTS[accent].to_bytes(3, "little")
        for offset in (merge.accents if merge else ACCENT_OFFSETS):
            if table[offset:offset + 4] != bytes.fromhex("00fcffff"):
                raise ValueError("Unexpected accent color or alpha")
            table[offset:offset + 3] = rgb
    if preserve and preset is None and accent is None:
        offset = (merge.dark if merge else OFFSETS)[0] - 1
        if table[offset - 3:offset + 5] != bytes.fromhex("0800001d121212ff"):
            raise ValueError("Unexpected opaque color encoding")
        table[offset] = 0x1c
    return table


def signature_entry(name):
    if not name.startswith("META-INF/"):
        return False
    leaf = name[len("META-INF/"):]
    return "/" not in leaf and (leaf.upper() == "MANIFEST.MF"
                                 or leaf.upper().endswith((".SF", ".RSA", ".DSA", ".EC")))


def check_archives(original, patched, color, quick_cut, accent=None, privacy=(), feed_ads=False,
                   arm64_only=False, resigned=False, merge=None):
    if merge:
        check_resources(original, merge.digest, merge.dark, merge.layout)
    else:
        check_resources(original)
    with ZipFile(original) as src, ZipFile(patched) as dst:
        source = {x.filename: x for x in src.infolist()}
        target = {x.filename: x for x in dst.infolist()}
        if len(source) != len(src.infolist()) or len(target) != len(dst.infolist()):
            raise ValueError("Duplicate APK entries")
        allowed = {"resources.arsc"}
        if quick_cut or privacy:
            allowed.add("AndroidManifest.xml")
        if quick_cut:
            allowed.add(merge.layout if merge else QUICK_CUT)
        extra = set()
        if feed_ads:
            allowed |= {name for name in source if re.fullmatch(r"classes(?:\d+)?\.dex", name)}
            allowed |= {"assets/dexopt/baseline.prof", "assets/dexopt/baseline.profm"}
            extra = {"classes12.dex", "assets/art-profile/baseline.prof"}
        stripped = set()
        if arm64_only:
            stripped = {k for k in source if re.fullmatch(r"lib/(?:armeabi-v7a|x86|x86_64)/[^/]+\.so", k)}
            if not any(re.fullmatch(r"lib/arm64-v8a/[^/]+\.so", k) for k in source):
                raise ValueError("Missing original ARM64 libraries")
            if stripped & target.keys():
                raise ValueError("Expected all non-ARM64 libraries to be stripped")
        # Re-signing can replace the v1 signature files, including MANIFEST.MF.
        # This comparison does not establish the identity of the output signer.
        # apksigner removes the original source stamp when signing with a different key.
        if resigned and "stamp-cert-sha256" in source and source["stamp-cert-sha256"].file_size == 32:
            stripped.add("stamp-cert-sha256")
        if (source.keys() - target.keys()) - stripped - {k for k in source if signature_entry(k)}:
            raise ValueError("Unexpected removed APK entries")
        signatures = {k for k in target if signature_entry(k)} if resigned else set()
        if (target.keys() - source.keys()) - extra - signatures:
            raise ValueError("Unexpected added APK entries")
        for name in (source.keys() & target.keys()) - allowed - signatures:
            if (source[name].CRC, source[name].file_size) != (target[name].CRC, target[name].file_size):
                raise ValueError(f"Unexpected APK entry change: {name}")
            # Compare the uncompressed payloads, not just CRC metadata.
            with src.open(name) as a, dst.open(name) as b:
                while True:
                    chunk = a.read(1024 * 1024)
                    other = b.read(1024 * 1024)
                    if chunk != other:
                        raise ValueError(f"Unexpected APK payload change: {name}")
                    if not chunk:
                        break
        expected = expected_table(src.read("resources.arsc"), color, accent, preserve=bool(quick_cut or privacy), merge=merge)
        if dst.read("resources.arsc") != expected:
            raise ValueError("Resource table differs beyond the selected color bytes")


PRIVACY = {
    "ad-id": ["com.google.android.gms.permission.AD_ID", "android.permission.ACCESS_ADSERVICES_AD_ID"],
    "attribution": ["android.permission.ACCESS_ADSERVICES_ATTRIBUTION"],
    "contacts": ["android.permission.READ_CONTACTS"] * 2 + [
        "android.permission.WRITE_CONTACTS", "android.permission.READ_PROFILE"],
    "background-location": ["android.permission.ACCESS_BACKGROUND_LOCATION"],
    "media-location": ["android.permission.ACCESS_MEDIA_LOCATION"],
    "direct-share": [],
    "promoted": ["android.permission.POST_PROMOTED_NOTIFICATIONS"],
    "full-screen": ["android.permission.USE_FULL_SCREEN_INTENT"],
}


def check_manifest(original, patched, options, merge=None):
    """Remove only requested declarations from a reference tree before comparing."""
    from collections import Counter
    from copy import deepcopy
    expected = deepcopy(original)
    names = Counter(name for key in set(options) for name in PRIVACY[key])
    shortcuts = "android.app.shortcuts"
    chooser = "android.service.chooser.chooser_target_service"
    if "direct-share" in options:
        names.update({shortcuts: 309 if merge else 302, chooser: 1})
    found = Counter()

    def prune(parent):
        kept = []
        for node in parent["children"]:
            attrs = node["attrs"]
            name = attrs.get("0x01010003", "").split(" (Raw:")[0].strip('"')
            permission = (parent is expected and node["tag"] in
                          ("uses-permission", "uses-permission-sdk-23"))
            share = (parent["tag"] in ("activity", "activity-alias")
                     and node["tag"] == "meta-data" and name in (shortcuts, chooser))
            if name in names and (share or permission) and not node["children"]:
                if name == shortcuts and attrs.get("0x01010025") != ("@0x7f160138" if merge else "@0x7f160139"):
                    raise ValueError("Unexpected shortcuts resource")
                if name == chooser and '"com.snap.shortcuts.list.SnapChooserTargetService"' not in attrs.get("0x01010024", ""):
                    raise ValueError("Unexpected Direct Share service")
                found[name] += 1
            else:
                prune(node)
                kept.append(node)
        parent["children"] = kept

    prune(expected)
    if found != names:
        raise ValueError("Missing or duplicate manifest targets")
    if expected != patched:
        raise ValueError("Manifest differs from the requested changes")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("patched", type=Path)
    parser.add_argument("--color", choices=PRESETS)
    parser.add_argument("--accent", choices=ACCENTS)
    parser.add_argument("--merge-1437", choices=MERGES,
                        help="Compare against an unpatched full 14.37.0.56 APKM merge.")
    parser.add_argument("--quick-cut", action="store_true")
    parser.add_argument("--resigned", action="store_true",
                        help="Allow replacement v1 signature files. Verify signing separately.")
    parser.add_argument("--arm64-only", action="store_true",
                        help="Expect removal of all armeabi-v7a, x86 and x86_64 .so files.")
    parser.add_argument("--privacy", choices=PRIVACY, action="append", default=[])
    parser.add_argument("--feed-ads", action="store_true", help="Verify non-DEX resources only. Run VerifyFeedAds.java separately.")
    parser.add_argument("--aapt", default=shutil.which("aapt2"))
    args = parser.parse_args(argv)
    try:
        if not (args.color or args.accent or args.quick_cut or args.privacy or args.feed_ads):
            raise ValueError("Specify at least one applied patch")
        if not args.aapt:
            raise ValueError("aapt2 is required")
        merge = MERGES.get(args.merge_1437)
        layout = merge.layout if merge else QUICK_CUT
        if args.quick_cut:
            check_quick_cut(parse_tree(dump_xml(args.aapt, args.original, layout)),
                            parse_tree(dump_xml(args.aapt, args.patched, layout)),
                            "@0x7f133927" if merge else OFFER_TEXT_ID)
        if args.quick_cut or args.privacy:
            check_manifest(parse_tree(dump_xml(args.aapt, args.original, "AndroidManifest.xml")),
                           parse_tree(dump_xml(args.aapt, args.patched, "AndroidManifest.xml")),
                           args.privacy, merge)
        check_archives(args.original, args.patched, args.color, args.quick_cut, args.accent,
                       args.privacy, args.feed_ads, args.arm64_only, args.resigned, merge)
    except (OSError, ValueError, BadZipFile, subprocess.SubprocessError) as exc:
        print(f"OUTPUT VERIFICATION FAILED: {exc}", file=sys.stderr)
        return 1
    print("Expected resources and manifest verified. APK signatures are not checked.")
    if args.feed_ads:
        print("Feed-ad DEX/profile changes require separate bytecode verification.")
    print("Runtime behavior and account safety are not verified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
