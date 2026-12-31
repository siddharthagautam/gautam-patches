from contextlib import redirect_stdout
from io import StringIO
import unittest

from snapchat_emulator import AVD, PACKAGE, smoke


class EmulatorTests(unittest.TestCase):
    def setUp(self):
        self.commands = []
        self.answers = {
            "devices -l": "192.168.0.2:123 device transport_id:2\nemulator-5554 device transport_id:8",
            "-s emulator-5554 emu avd name": AVD + "\nOK",
            "getprop ro.kernel.qemu": "1", "getprop ro.build.version.sdk": "37",
            "getprop sys.boot_completed": "1", "getprop ro.product.cpu.abilist": "x86_64,arm64-v8a",
            "pm list packages -u " + PACKAGE: "", "settings get global airplane_mode_on": "1",
            "ip -4 route show table all": "", "ip -6 route show table all": "",
            "install -R test.apk": "Success",
            "am start -W -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -p " + PACKAGE: "Status: ok",
            "pidof " + PACKAGE: "1234", "dumpsys activity exit-info " + PACKAGE: "Historical Process Exit",
        }

    def run_command(self, *args):
        cmd = " ".join(args)
        self.commands.append(cmd)
        return self.answers[cmd.removeprefix("-t 8 ").removeprefix("shell ")]

    def launch(self):
        with redirect_stdout(StringIO()):
            smoke(self.run_command, "test.apk", lambda _: None)

    def test_only_emulator(self):
        self.launch()
        self.assertTrue(all(cmd.startswith("-t 8 ") for cmd in self.commands[2:]))
        self.assertIn("-t 8 install -R test.apk", self.commands)

    def test_phone_only(self):
        self.answers["devices -l"] = "192.168.0.2:123 device transport_id:2"
        with self.assertRaises(ValueError):
            self.launch()
        self.assertEqual(self.commands, ["devices -l"])

    def test_refuse_unsafe_target(self):
        for key, val in [("-s emulator-5554 emu avd name", "Other"),
                         ("getprop ro.kernel.qemu", "0"),
                         ("getprop ro.product.cpu.abilist", "x86_64"),
                         ("pm list packages -u " + PACKAGE, "package:" + PACKAGE),
                         ("settings get global airplane_mode_on", "0"),
                         ("ip -6 route show table all", "default via 1234::")]:
            original = self.answers[key]
            self.answers[key] = val
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.launch()
            self.assertFalse(any(" install " in cmd for cmd in self.commands))
            self.answers[key] = original

    def test_decline_crash(self):
        for reason in (4, 5, 6):
            self.answers["dumpsys activity exit-info " + PACKAGE] = f"reason={reason}"
            with self.assertRaisesRegex(ValueError, "Crash"):
                self.launch()

    def test_unreadable_history(self):
        self.answers["dumpsys activity exit-info " + PACKAGE] = "Permission Denial"
        with self.assertRaisesRegex(ValueError, "unknown"):
            self.launch()

    def test_network_returns_during_launch(self):
        def reconnect(_):
            self.answers["ip -4 route show table all"] = "default via 10.0.2.2"
        with redirect_stdout(StringIO()), self.assertRaisesRegex(ValueError, "network route"):
            smoke(self.run_command, "test.apk", reconnect)
