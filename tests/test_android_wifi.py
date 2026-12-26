import unittest

from winsharecast.infrastructure.receivers.android import parse_mdns
from winsharecast.infrastructure.receivers.miracast import MiracastReceiver


class MdnsTest(unittest.TestCase):
    def test_parse(self):
        out = ("List of discovered mdns services\n"
               "adb-R58M123-AbCdEf\t_adb-tls-connect._tcp\t192.168.50.88:37123\n"
               "adb-R58M123-AbCdEf\t_adb-tls-pairing._tcp\t192.168.50.88:41001\n"
               "garbage line\n")
        self.assertEqual(parse_mdns(out), {"pair": ["192.168.50.88:41001"], "connect": ["192.168.50.88:37123"]})
        self.assertEqual(parse_mdns(""), {"pair": [], "connect": []})


class MiracastTest(unittest.TestCase):
    def test_not_one_shot(self):
        self.assertFalse(MiracastReceiver.one_shot)
        self.assertFalse(MiracastReceiver().running)


if __name__ == "__main__":
    unittest.main()
