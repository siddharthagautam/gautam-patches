"""Read-only Windows ADB checks. Start local ADB and connect the phone first."""
from collections import Counter
import re
import shutil
import subprocess
import sys

from snapchat_preflight import PACKAGE, VERSION, VERSION_CODE

ORIGINAL_CODES = {VERSION: VERSION_CODE, "14.37.0.56": "335872"}


def diagnose(run):
    rows = run("devices", "-l").splitlines()
    phones = [m.group(1) for line in rows if (m := re.match(
        r"^\S+\s+device\s+.*\bmodel:SM[-_]S948\w*\b.*\btransport_id:(\d+)\b", line))]
    if len(phones) != 1:
        raise ValueError("Expected one authorized SM-S948 series device. Check adb.exe devices -l.")

    def shell(command):
        return run("-t", phones[0], "shell", command)

    sdk = shell("getprop ro.build.version.sdk").strip()
    if not sdk.isdecimal():
        raise ValueError("Could not read Android API level.")
    print("Android API", sdk)
    ok = True
    for package in (PACKAGE, "app.morphe.manager"):
        info = shell(f"dumpsys package {package} | grep -E '^[ ]*version(Name|Code)='")
        names = set(re.findall(r"versionName=([A-Za-z0-9._+-]+)(?=\s|$)", info))
        codes = set(re.findall(r"versionCode=(\d+)", info))
        if len(names) != 1 or len(codes) != 1:
            print(package, "version unavailable or ambiguous")
            ok = False
            continue
        name, code = next(iter(names)), next(iter(codes))
        print(package, name, code)
        if package == PACKAGE:
            expected = ORIGINAL_CODES.get(name)
            if code != expected:
                print(f"Expected original {name} ({expected})." if expected else "Unknown Snapchat version.")
                print("Do not use this install as patch input. Verify a separate original.")
                ok = False
            elif name != VERSION:
                print("Experimental version match only. Verify original with snapchat_candidate.py.")
        # Filter on the device. No logcat, screens, messages, or exit descriptions in the report.
        history = shell(f"dumpsys activity exit-info {package} | grep -oE ' reason=[0-9]+'")
        reasons = Counter(re.findall(r"\breason=(\d+)", history))
        if reasons:
            print("Retained exits", sum(reasons.values()), "crash", reasons["4"],
                  "native crash", reasons["5"], "ANR", reasons["6"])
        else:
            print("No readable exit records. Crash status unknown.")
    print("Version and historical exits only. Patch selection and runtime behavior remain unverified.")
    return 0 if ok else 1


def main():
    adb = shutil.which("adb.exe") or shutil.which("adb")
    if not adb:
        print("ADB unavailable.", file=sys.stderr)
        return 1

    def run(*args):
        result = subprocess.run([adb, "-H", "127.0.0.1", "-P", "5037", *args],
                                capture_output=True, text=True, errors="replace", timeout=12)
        if result.returncode and not (result.returncode == 1 and args[-1].startswith("dumpsys ")):
            raise OSError
        return result.stdout

    try:
        return diagnose(run)
    except ValueError as exc:
        print(exc, file=sys.stderr)
    except (OSError, subprocess.TimeoutExpired):
        print("Local ADB unavailable or command failed. Check adb.exe devices -l.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
