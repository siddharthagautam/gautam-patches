#!/usr/bin/env python3
"""Read-only preflight for Gautam's existing Snapchat patches (Python 3.10+).

Requires Android SDK build-tools aapt/aapt2 and apksigner on PATH (or
explicit paths). No installation, network calls, or APK modifications.
"""
import argparse
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile, BadZipFile

PACKAGE = "com.snapchat.android"
VERSION = "14.35.1.0"
VERSION_CODE = "332472"
CERT = "2f1caafca1ed30d0b4e38863eefabea0e815711fa4cf79b822519a8259d95a58"
TABLE_HASH = "f731ef6a8c461a8597303833e51de540d0c06c4a46732a6cf98520fe11087517"
OFFSETS = (43_421_856, 63_036_820, 63_038_856)
QUICK_CUT = "res/PL2.xml"


def check_resources(path, table_hash=TABLE_HASH, offsets=OFFSETS, layout=QUICK_CUT):
    """Verify original resource inputs without unpacking third-party assets."""
    with ZipFile(path) as apk:
        for member in ("AndroidManifest.xml", "resources.arsc", layout):
            if apk.namelist().count(member) != 1:
                raise ValueError(f"Expected exactly one {member}")
        with apk.open("resources.arsc") as table:
            digest = hashlib.sha256()
            while chunk := table.read(1024 * 1024):
                digest.update(chunk)
            if digest.hexdigest() != table_hash:
                raise ValueError("Resource table SHA-256 differs from supported APK")
            for offset in offsets:
                if offset < 0 or offset + 4 > apk.getinfo("resources.arsc").file_size:
                    raise ValueError(f"Resource offset outside table: {offset}")
                table.seek(offset)
                if table.read(4) != bytes.fromhex("121212ff"):
                    raise ValueError(f"Unexpected native dark color at {offset}")


def check_badging(output):
    line = next((line for line in output.splitlines() if line.startswith("package: ")), "")
    attrs = dict(re.findall(r"(\w+)='([^']*)'", line))
    if (attrs.get("name"), attrs.get("versionName"), attrs.get("versionCode")) != (
        PACKAGE, VERSION, VERSION_CODE
    ):
        raise ValueError("Package or version differs from supported Snapchat build")
    if attrs.get("split") or re.search(r"^split:", output, flags=re.MULTILINE):
        raise ValueError("Split APK detected; a standalone APK is required")


def check_signer(output):
    fingerprints = {
        value.replace(":", "").lower()
        for value in re.findall(
            r"^Signer #\d+ certificate SHA-256 digest:\s*([0-9a-fA-F:]+)\s*$",
            output, flags=re.MULTILINE
        )
    }
    if fingerprints != {CERT}:
        raise ValueError("Signing certificate differs from supported original APK")


def run_tool(command):
    result = subprocess.run(command, capture_output=True, text=True, timeout=120)
    if result.returncode:
        raise ValueError(f"{Path(command[0]).name} failed (exit {result.returncode})")
    return result.stdout


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("--aapt", default=shutil.which("aapt2") or shutil.which("aapt"))
    parser.add_argument("--apksigner", default=shutil.which("apksigner"))
    args = parser.parse_args(argv)
    try:
        path = args.apk.resolve(strict=True)
        if not path.is_file() or path.suffix.lower() != ".apk":
            raise ValueError("Provide a standalone .apk, not an APKM bundle")
        if not args.aapt or not args.apksigner:
            raise ValueError("Android build-tools aapt/aapt2 and apksigner are required")
        check_badging(run_tool([args.aapt, "dump", "badging", str(path)]))
        check_signer(run_tool([args.apksigner, "verify", "--print-certs", str(path)]))
        check_resources(path)
    except (OSError, ValueError, BadZipFile, subprocess.SubprocessError) as exc:
        print(f"PREFLIGHT FAILED: {exc}", file=sys.stderr)
        return 1
    print(f"PREFLIGHT PASSED: {PACKAGE} {VERSION} ({VERSION_CODE})")
    print("Original signer and resource table match. Quick Cut layout entry exists.")
    print("Morphe patch application, Quick Cut XML structure, and runtime behavior remain untested.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
