
import io
import threading
import time
import unittest

from winsharecast.infrastructure.streaming.http_server import TsBroadcaster


class BroadcasterTest(unittest.TestCase):
    def test_two_clients_get_data(self):
        src = io.BytesIO(b"x" * 188 * 64 * 3)
        hub = TsBroadcaster(src)
        a, b = hub.subscribe(), hub.subscribe()
        hub.start()
        hub.join(2)
        self.assertEqual(len(a), 3)
        self.assertEqual(len(b), 3)
        hub.unsubscribe(a)
        hub.unsubscribe(a)
        self.assertEqual(hub._clients, [b])


if __name__ == "__main__":
    unittest.main()
