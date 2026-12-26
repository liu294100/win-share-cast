
import unittest
from unittest import mock

from winsharecast.infrastructure import network


class NetworkTest(unittest.TestCase):
    def test_is_lan(self):
        self.assertTrue(network.is_lan("192.168.50.193"))
        self.assertTrue(network.is_lan("10.1.2.3"))
        for ip in ("198.18.0.1", "100.92.159.12", "169.254.1.1", "127.0.0.1", "8.8.8.8", "192.168.137.1"):
            self.assertFalse(network.is_lan(ip), ip)

    def test_tun_default_route_is_skipped(self):
        ips = ["198.18.0.1", "100.92.159.12", "192.168.50.193", "192.168.137.1"]
        with mock.patch.object(network, "_route_ip", return_value="198.18.0.1"), \
             mock.patch.object(network, "_all_ips", return_value=ips):
            self.assertEqual(network.local_ip(), "192.168.50.193")
            self.assertEqual(network.ip_for("192.168.50.32"), "192.168.50.193")
            self.assertNotIn("198.18.0.1", network.local_ips())


if __name__ == "__main__":
    unittest.main()
