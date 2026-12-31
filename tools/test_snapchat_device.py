from contextlib import redirect_stdout
from io import StringIO
import unittest
from unittest.mock import Mock

from snapchat_device import diagnose


class DeviceTests(unittest.TestCase):
    row = "private:123 device product:abc model:SM_S948W device:abc transport_id:5\n"

    def test_refuse_ambiguous_or_offline(self):
        for rows in (self.row * 2, self.row.replace(" device ", " offline "), ""):
            run = Mock(return_value=rows)
            with self.assertRaises(ValueError):
                diagnose(run)
            run.assert_called_once_with("devices", "-l")

    def report(self, version, version_code=332472):
        run = Mock(side_effect=[
            self.row, "37",
            f"versionName={version}\nversionCode={version_code} minSdk=28",
            " reason=4 subreason=5\n reason=6\n reason=1",
            "versionName=2.13.0\nversionCode=123", ""])
        out = StringIO()
        with redirect_stdout(out):
            result = diagnose(run)
        for call in run.call_args_list[1:]:
            self.assertEqual(call.args[:3], ("-t", "5", "shell"))
            command = call.args[3]
            if command != "getprop ro.build.version.sdk":
                self.assertIn(command.split(" | ")[0], {
                    f"dumpsys {query} {pkg}" for query in ("package", "activity exit-info")
                    for pkg in ("com.snapchat.android", "app.morphe.manager")
                })
        return result, out.getvalue()

    def test_redacted_summary(self):
        code, text = self.report("14.35.1.0")
        self.assertEqual(code, 0)
        self.assertNotIn("private", text)
        self.assertIn("2.13.0", text)
        self.assertIn("Retained exits 3 crash 1 native crash 0 ANR 1", text)
        self.assertIn("Crash status unknown", text)

    def test_version_mismatch(self):
        code, text = self.report("14.37.0.56", 2147483647)
        self.assertEqual(code, 1)
        self.assertIn("14.37.0.56 (335872)", text)
        self.assertIn("app.morphe.manager", text)

    def test_experimental_version_pair(self):
        code, text = self.report("14.37.0.56", 335872)
        self.assertEqual(code, 0)
        self.assertIn("Experimental", text)
        self.assertEqual(self.report("14.37.0.56", 332472)[0], 1)
        self.assertEqual(self.report("14.38.0.0", 335872)[0], 1)

    def test_matching_name_with_different_code(self):
        self.assertEqual(self.report("14.35.1.0", 2147483647)[0], 1)

    def test_missing_manager(self):
        run = Mock(side_effect=[self.row, "37", "versionName=14.35.1.0 versionCode=332472",
                                " reason=1", ""])
        with redirect_stdout(StringIO()) as out:
            self.assertEqual(diagnose(run), 1)
        self.assertIn("app.morphe.manager version unavailable", out.getvalue())
