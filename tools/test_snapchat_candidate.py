from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from snapchat_candidate import identity, inventory
from snapchat_preflight import CERT, check_badging

BASE = "package: name='com.snapchat.android' versionCode='123' versionName='14.37.0.56'"
SPLIT = BASE + " split='config.arm64_v8a'"
SIGNER = f"Signer #1 certificate SHA-256 digest: {CERT}"
XML = """E: manifest
  E: uses-permission
    A: android:name(0x01010003)="android.permission.READ_CONTACTS"
  E: uses-permission-sdk-23
    A: android:name(0x01010003)="android.permission.READ_CONTACTS"
  E: application
    E: activity-alias
      E: meta-data
        A: android:name(0x01010003)="android.app.shortcuts"
"""


class CandidateTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        buf = BytesIO()
        with ZipFile(buf, "w") as z:
            z.writestr("resources.arsc", b"fixture")
            z.writestr("classes.dex", b"fixture")
        self.apk = buf.getvalue()

    def bundle(self, *badges, signers=None):
        path = self.folder / "test.apkm"
        with ZipFile(path, "w") as z:
            for i in range(len(badges)):
                z.writestr(f"nested/{i}.apk", self.apk)
        entries = iter(badges)
        signatures = iter(signers or [SIGNER] * len(badges))
        return inventory(path, lambda kind, *_: next(entries) if kind == "badging" else XML,
                         lambda _: next(signatures))

    def test_candidate_does_not_pass_stable(self):
        with self.assertRaises(ValueError):
            check_badging(BASE)

    def test_standalone(self):
        path = self.folder / "original.apk"
        path.write_bytes(self.apk)
        report = inventory(path, lambda kind, *_: BASE if kind == "badging" else XML, lambda _: SIGNER)
        self.assertEqual(report["input_sha256"], report["base_sha256"])
        self.assertEqual(report["base_dex_count"], 1)

    def test_split_before_base(self):
        report = self.bundle(SPLIT, BASE)
        self.assertEqual(report["splits"], ["config.arm64_v8a"])
        counts = report["base_declarations"]
        self.assertEqual(counts["contacts"]["android.permission.READ_CONTACTS"], 2)
        self.assertEqual(counts["direct-share"]["android.app.shortcuts"], 1)

    def test_wrong_split_signer(self):
        with self.assertRaisesRegex(ValueError, "certificate"):
            self.bundle(BASE, SPLIT, signers=[SIGNER, SIGNER.replace(CERT, "0" * 64)])

    def test_config_split_inherits_base_version(self):
        report = self.bundle(BASE, SPLIT.replace("14.37.0.56", ""))
        self.assertEqual(report["version_code"], "123")
        with self.assertRaises(ValueError):
            self.bundle(BASE.replace("14.37.0.56", ""), SPLIT)
        with self.assertRaises(ValueError):
            self.bundle(BASE, SPLIT.replace("14.37.0.56", "14.35.1.0"))

    def test_wrong_build(self):
        for bad in (BASE.replace("14.37.0.56", "14.35.1.0"), BASE.replace("123", "unknown"),
                    BASE.replace("com.snapchat.android", "example.fixture")):
            with self.assertRaises(ValueError):
                identity(bad)

    def test_mixed_codes(self):
        with self.assertRaisesRegex(ValueError, "mixed"):
            self.bundle(BASE, SPLIT.replace("123", "124"))

    def test_missing_or_duplicate_parts(self):
        for entries in ((), (SPLIT,), (BASE, BASE), (BASE, SPLIT, SPLIT)):
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                self.bundle(*entries)
