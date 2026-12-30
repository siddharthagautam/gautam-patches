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

    def report(self, version):
        run = Mock(side_effect=[
            self.row, "37", "package:app.morphe.manager\n",
            f"versionName={version}\nversionCode=332472 minSdk=28",
            " reason=4 subreason=5\n reason=6\n reason=1",
            "versionName=2.13.0\nversionCode=123", ""])
        out = StringIO()
        with redirect_stdout(out):
            result = diagnose(run)
        for call in run.call_args_list[1:]:
            self.assertEqual(call.args[:3], ("-t", "5", "shell"))
            self.assertTrue(call.args[3].startswith(("getprop ", "pm list ", "dumpsys ")))
        return result, out.getvalue()

    def test_redacted_summary(self):
        code, text = self.report("14.35.1.0")
        self.assertEqual(code, 0)
        self.assertNotIn("private", text)
        self.assertIn("2.13.0", text)
        self.assertIn("Retained exits 3 crash 1 native crash 0 ANR 1", text)
        self.assertIn("Crash status unknown", text)

    def test_version_mismatch(self):
        self.assertEqual(self.report("14.37.0.56")[0], 1)
