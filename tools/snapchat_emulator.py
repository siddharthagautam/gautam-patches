"""Offline Android 17 startup check. Only the dedicated, empty local AVD is eligible."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import time

AVD = "Gautam_Test_37"
PACKAGE = "com.snapchat.android"


def select(run):
    matches = []
    for row in run("devices", "-l").splitlines():
        match = re.fullmatch(r"(emulator-\d+)\s+device\s+.*\btransport_id:(\d+)\s*", row)
        if match:
            serial, transport = match.groups()
            if run("-s", serial, "emu", "avd", "name").splitlines()[:1] == [AVD]:
                matches.append(transport)
    if len(matches) != 1:
        raise ValueError(f"Start exactly one {AVD} emulator in Android Studio Device Manager.")
    return matches[0]


def smoke(run, apk=None, wait=time.sleep):
    transport = select(run)

    def device(*args):
        return run("-t", transport, *args).strip()

    def shell(*args):
        return device("shell", *args)

    if (shell("getprop", "ro.kernel.qemu") != "1" or
            shell("getprop", "ro.build.version.sdk") != "37" or
            shell("getprop", "sys.boot_completed") != "1" or
            "arm64-v8a" not in shell("getprop", "ro.product.cpu.abilist").split(",")):
        raise ValueError("Expected a booted Android 17 emulator with ARM64 support.")
    if shell("pm", "list", "packages", "-u", PACKAGE):
        raise ValueError("Snapchat package already present. No replacement or data changes.")
    print("Dedicated Android 17 emulator ready. Snapchat absent.")
    if apk is None:
        return

    def offline():
        if shell("settings", "get", "global", "airplane_mode_on") != "1":
            raise ValueError("Enable airplane mode in the test AVD.")
        for family in ("-4", "-6"):
            if re.search(r"(?m)^default\b", shell("ip", family, "route", "show", "table", "all")):
                raise ValueError("Emulator has a default network route. Disable Wi-Fi and mobile data.")

    offline()
    if "Success" not in device("install", "-R", str(apk)):
        raise ValueError("Fresh install failed.")
    offline()
    result = shell("am", "start", "-W", "-a", "android.intent.action.MAIN",
                   "-c", "android.intent.category.LAUNCHER", "-p", PACKAGE)
    if "Status: ok" not in result:
        raise ValueError("Launcher did not report success.")
    wait(12)
    offline()
    if not shell("pidof", PACKAGE):
        raise ValueError("App exited during startup.")
    history = shell("dumpsys", "activity", "exit-info", PACKAGE)
    if re.search(r"\breason=(4|5|6)\b", history):
        raise ValueError("Crash or ANR recorded.")
    if "Historical Process Exit" not in history and not re.search(r"\breason=\d+", history):
        raise ValueError("Process alive, but exit history unavailable. Crash status unknown.")
    print("Process alive after 12 seconds. No crash or ANR found in retained exits.")
    print("No sign-in, feed, camera or account safety claim.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", type=Path, help="Fresh signed test build for the empty AVD only.")
    args = parser.parse_args()
    sdk = Path(os.getenv("ANDROID_HOME") or Path.home() / "AppData/Local/Android/Sdk")
    adb = sdk / "platform-tools/adb.exe"

    def run(*command):
        p = subprocess.run([adb, "-H", "127.0.0.1", "-P", "5037", *command],
                           capture_output=True, text=True, errors="replace", timeout=120)
        if p.returncode:
            raise ValueError("Local ADB command failed. Check Device Manager and the emulator state.")
        return p.stdout

    try:
        if args.install:
            path = args.install.resolve(strict=True)
            build = sdk / "build-tools/36.0.0"
            badging = subprocess.check_output([build / "aapt2.exe", "dump", "badging", path],
                                              text=True, errors="replace", timeout=60)
            if not badging.startswith(f"package: name='{PACKAGE}' versionCode='335872' versionName='14.37.0.56'"):
                raise ValueError("Unexpected test APK.")
            java = Path(os.getenv("JAVA_HOME") or "C:/Program Files/Android/Android Studio/jbr") / "bin/java.exe"
            subprocess.run([java, "-jar", build / "lib/apksigner.jar", "verify", path],
                           check=True, timeout=60, capture_output=True)
        smoke(run, args.install)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
