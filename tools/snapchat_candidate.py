"""Read-only inventory for Snapchat 14.37.0.56. Never grants patch compatibility."""
import argparse
from collections import Counter
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

from snapchat_preflight import PACKAGE, check_signer
from snapchat_verify_output import PRIVACY, parse_tree

CANDIDATE = "14.37.0.56"
LIMIT = 1024 ** 3


@contextmanager
def parts(path):
    if path.suffix.lower() == ".apk":
        yield [path]
        return
    if path.suffix.lower() != ".apkm":
        raise ValueError("Expected .apk or .apkm")
    with ZipFile(path) as bundle, TemporaryDirectory() as tmp:
        entries = [x for x in bundle.infolist() if x.filename.lower().endswith(".apk")]
        if not entries or len(entries) > 256 or sum(x.file_size for x in entries) > LIMIT:
            raise ValueError("Missing or oversized APK collection")
        if len({x.filename.casefold() for x in entries}) != len(entries):
            raise ValueError("Duplicate bundle member")
        files = []
        for i, entry in enumerate(entries):
            dest = Path(tmp) / f"{i}.apk"
            with bundle.open(entry) as src, dest.open("xb") as out:
                shutil.copyfileobj(src, out)
            files.append(dest)
        yield files


def identity(badging):
    line = next((s for s in badging.splitlines() if s.startswith("package: ")), "")
    attrs = dict(re.findall(r"(\w+)='([^']*)'", line))
    code = attrs.get("versionCode", "")
    split = attrs.get("split", "")
    # Android config splits can inherit the version name from their signed base.
    version = attrs.get("versionName", "")
    if attrs.get("name") != PACKAGE or (version != CANDIDATE and not (split and not version)):
        raise ValueError("Wrong package or candidate version")
    if not re.fullmatch(r"[1-9][0-9]{0,9}", code) or int(code) > 2147483647:
        raise ValueError("Invalid version code")
    if "split" in attrs and not re.fullmatch(r"[\w.]+", split):
        raise ValueError("Invalid split name")
    return code, split


def digest(stream):
    h = hashlib.sha256()
    while chunk := stream.read(1024 * 1024):
        h.update(chunk)
    return h.hexdigest()


def targets(root):
    if root["tag"] != "manifest":
        raise ValueError("Missing manifest root")
    def name(node):
        return node["attrs"].get("0x01010003", "").partition(" (Raw:")[0].strip('"')
    perms = Counter(name(n) for n in root["children"]
                    if n["tag"] in ("uses-permission", "uses-permission-sdk-23"))
    result = {key: {p: perms[p] for p in sorted(set(names))}
              for key, names in PRIVACY.items() if names}
    meta = Counter(name(n) for app in root["children"] if app["tag"] == "application"
                   for act in app["children"] if act["tag"] in ("activity", "activity-alias")
                   for n in act["children"] if n["tag"] == "meta-data")
    result["direct-share"] = {key: meta[key] for key in
                              ("android.app.shortcuts", "android.service.chooser.chooser_target_service")}
    return result


def inventory(path, inspect, verify):
    with parts(path) as files:
        by_split = {}
        codes = set()
        for apk in files:
            check_signer(verify(apk))
            code, split = identity(inspect("badging", apk))
            if split in by_split:
                raise ValueError("Duplicate base or split")
            by_split[split] = apk
            codes.add(code)
        if "" not in by_split or len(codes) != 1:
            raise ValueError("Missing base or mixed version codes")
        base = by_split[""]
        with ZipFile(base) as z:
            if len(set(z.namelist())) != len(z.infolist()):
                raise ValueError("Duplicate base entries")
            if "resources.arsc" not in z.namelist() or z.getinfo("resources.arsc").file_size > LIMIT:
                raise ValueError("Missing or oversized base resource table")
            with z.open("resources.arsc") as src:
                table = digest(src)
            size = z.getinfo("resources.arsc").file_size
            dex = sum(bool(re.fullmatch(r"classes\d*\.dex", n)) for n in z.namelist())
        manifest = parse_tree(inspect("xmltree", base, "--file", "AndroidManifest.xml"))
        with base.open("rb") as src:
            base_hash = digest(src)
        with path.open("rb") as src:
            source_hash = digest(src)
        return dict(version=CANDIDATE, version_code=codes.pop(), splits=sorted(set(by_split) - {""}),
                    input_sha256=source_hash, base_sha256=base_hash, base_table_sha256=table,
                    base_table_bytes=size, base_dex_count=dex, base_declarations=targets(manifest))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--build-tools", type=Path)
    args = parser.parse_args()
    try:
        sdk = Path(os.getenv("ANDROID_HOME") or os.getenv("ANDROID_SDK_ROOT") or
                   Path.home() / "AppData/Local/Android/Sdk")
        build = args.build_tools
        if not build:
            versions = [p for p in (sdk / "build-tools").glob("*")
                        if re.fullmatch(r"\d+\.\d+\.\d+", p.name)]
            if not versions:
                raise ValueError("Specify --build-tools pointing to an SDK build-tools version")
            build = max(versions, key=lambda p: tuple(map(int, p.name.split("."))))
        aapt = build / ("aapt2.exe" if os.name == "nt" else "aapt2")
        java = shutil.which("java") or Path(os.getenv("JAVA_HOME") or
                                            "C:/Program Files/Android/Android Studio/jbr") / "bin/java.exe"

        def run(*command):
            result = subprocess.run(command, capture_output=True, encoding="utf-8",
                                    errors="replace", timeout=120)
            if result.returncode:
                raise ValueError(f"{Path(command[0]).name} failed. Check input and SDK tools.")
            return result.stdout

        def inspect(kind, apk, *extra):
            return run(aapt, "dump", kind, apk, *extra)

        def verify(apk):
            return run(java, "-jar", build / "lib/apksigner.jar", "verify", "--print-certs", apk)

        report = inventory(args.file, inspect, verify)
    except (OSError, ValueError, BadZipFile, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"Candidate inspection failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    print("Inventory only. Split completeness, patch compatibility and runtime are unverified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
