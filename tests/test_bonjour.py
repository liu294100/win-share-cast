import tempfile
import unittest
from pathlib import Path

from winsharecast.infrastructure.receivers.uxplay import _dnssd_failed


class DnssdTest(unittest.TestCase):
    def test_last_run_only(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "u.log"
            f.write_text("UxPlay 1.73.7\n*** ERROR: dnssd_register_raop failed\nUxPlay 1.73.7\nInitialized server socket(s)\n")
            self.assertFalse(_dnssd_failed(f))
            f.write_text("UxPlay 1.73.7\nInitialized\n*** ERROR: dnssd_register_raop failed with error code -65563\n")
            self.assertTrue(_dnssd_failed(f))
            self.assertFalse(_dnssd_failed(Path(d) / "missing.log"))


if __name__ == "__main__":
    unittest.main()
