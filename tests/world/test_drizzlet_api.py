import unittest
import urllib.request
import urllib.error
import json
import time
import socket
import pygame
from drizzlet.drizzlet_api import start_api_server, SharedGameState

class TestDrizzletAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        # Initialize display headlessly
        pygame.display.set_mode((1, 1), pygame.NOFRAME)
        
        # Find a free port
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.bind(('127.0.0.1', 0))
        cls.port = s.getsockname()[1]
        s.close()
        
        cls.server, cls.shared_state = start_api_server(port=cls.port)
        # Give server a moment to boot
        time.sleep(0.5)

    def test_get_state_empty(self):
        url = f"http://127.0.0.1:{self.port}/api/state"
        req = urllib.request.Request(url, method='GET')
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            self.assertEqual(data, {})

    def test_get_state_updated(self):
        test_state = {"score": 100, "stamina": 0.8, "coordinates": [400, 300]}
        self.shared_state.update_snapshot(test_state)
        url = f"http://127.0.0.1:{self.port}/api/state"
        req = urllib.request.Request(url, method='GET')
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            self.assertEqual(data, test_state)

    def test_post_input_click(self):
        pygame.event.clear()
        url = f"http://127.0.0.1:{self.port}/api/input"
        payload = {
            "event_type": "click",
            "details": {"pos": [150, 200], "button": 1}
        }
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, method='POST', headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req) as resp:
            self.assertEqual(resp.status, 202)
        
        # Give events a brief moment to propagate in the Pygame queue
        time.sleep(0.1)
        events = pygame.event.get()
        types = [e.type for e in events]
        self.assertIn(pygame.MOUSEBUTTONDOWN, types)
        self.assertIn(pygame.MOUSEBUTTONUP, types)

    def test_post_input_drag_cap(self):
        pygame.event.clear()
        url = f"http://127.0.0.1:{self.port}/api/input"
        payload = {
            "event_type": "drag_and_drop",
            "details": {
                "start_pos": [100, 100],
                "end_pos": [200, 200],
                "steps": 50,  # exceeds cap of 20
                "duration_ms": 10
            }
        }
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, method='POST', headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req) as resp:
            self.assertEqual(resp.status, 202)
        
        # Wait for drag thread to finish posting events
        time.sleep(0.2)
        events = pygame.event.get()
        motion_events = [e for e in events if e.type == pygame.MOUSEMOTION]
        # It must be capped to at most 20 motion steps
        self.assertTrue(len(motion_events) <= 20)
        self.assertTrue(len(motion_events) > 0)

    def test_lifecycle(self):
        url = f"http://127.0.0.1:{self.port}/api/lifecycle"
        req = urllib.request.Request(url, method='GET')
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            self.assertEqual(data.get("status"), "running")

if __name__ == '__main__':
    unittest.main()
