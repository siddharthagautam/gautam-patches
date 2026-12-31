import hashlib
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from snapchat_preflight import CERT, QUICK_CUT, check_badging, check_resources, check_signer


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "fixture.apk"
        self.table = bytes.fromhex("121212ff00000000121212ff")
        self.digest = hashlib.sha256(self.table).hexdigest()
        self.badging = "package: name='com.snapchat.android' versionCode='332472' versionName='14.35.1.0'"

    def tearDown(self):
        self.tmp.cleanup()

    def fixture(self, include_layout=True):
        with ZipFile(self.path, "w") as zip_file:
            zip_file.writestr("AndroidManifest.xml", b"fixture")
            zip_file.writestr("resources.arsc", self.table)
            if include_layout:
                zip_file.writestr(QUICK_CUT, b"fixture")

    def test_matching_resources(self):
        self.fixture()
        check_resources(self.path, self.digest, (0, 8))

    def test_resource_digest_mismatch(self):
        self.fixture()
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            check_resources(self.path, "0" * 64, (0, 8))

    def test_missing_layout(self):
        self.fixture(False)
        with self.assertRaisesRegex(ValueError, QUICK_CUT):
            check_resources(self.path, self.digest, (0, 8))

    def test_wrong_color(self):
        self.fixture()
        with self.assertRaisesRegex(ValueError, "Unexpected native dark color"):
            check_resources(self.path, self.digest, (4,))

    def test_offset_outside_table(self):
        self.fixture()
        with self.assertRaisesRegex(ValueError, "outside table"):
            check_resources(self.path, self.digest, (12,))

    def test_badging_match(self):
        check_badging(self.badging)

    def test_wrong_version(self):
        with self.assertRaisesRegex(ValueError, "Package or version"):
            check_badging(self.badging.replace("332472", "999"))

    def test_split_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Split APK"):
            check_badging(self.badging + " split='config.en'")

    def test_signer_match(self):
        check_signer("Signer #1 certificate SHA-256 digest: " + CERT.upper())

    def test_wrong_signer(self):
        with self.assertRaisesRegex(ValueError, "Signing certificate"):
            check_signer("Signer #1 certificate SHA-256 digest: " + "0" * 64)

    def test_multiple_signers_rejected(self):
        with self.assertRaisesRegex(ValueError, "Signing certificate"):
            check_signer("Signer #1 certificate SHA-256 digest: " + CERT +
                         "\nSigner #2 certificate SHA-256 digest: " + "0" * 64)


if __name__ == "__main__":
    unittest.main()
