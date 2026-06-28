import json
import time
import threading
import http.server
import urllib.parse
import socket
import pygame
INJECT_INPUT_EVENT = pygame.USEREVENT + 1
LIFECYCLE_EVENT = pygame.USEREVENT + 2

class SharedGameState:

    def __init__(self):
        self.lock = threading.Lock()
        self.serialized_state = '{}'
        self.state = {}
        self.status = 'running'
        self.restart_requested = False

    def update_snapshot(self, new_state_dict):
        with self.lock:
            self.state = dict(new_state_dict)
            self.serialized_state = json.dumps(self.state)
            if 'status' in self.state:
                self.status = self.state['status']

    def get_snapshot(self) -> str:
        with self.lock:
            return self.serialized_state

class DiagnosticAPIServer(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    shared_state = None

    def log_message(self, format, *args):
        pass

    def send_json_response(self, status_code, payload):
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(payload).encode('utf-8'))

    def do_GET(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        if path == '/api/state':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(self.shared_state.get_snapshot().encode('utf-8'))
        elif path == '/api/lifecycle':
            with self.shared_state.lock:
                status_val = self.shared_state.status
            self.send_json_response(200, {'status': status_val})
        else:
            self.send_json_response(404, {'error': 'Endpoint not found'})

    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        try:
            payload = json.loads(post_data.decode('utf-8'))
        except json.JSONDecodeError:
            self.send_json_response(400, {'error': 'Invalid JSON'})
            return
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        if path == '/api/input':
            self.handle_input_injection(payload)
        elif path == '/api/lifecycle':
            self.handle_lifecycle(payload)
        else:
            self.send_json_response(404, {'error': 'Endpoint not found'})

    def handle_input_injection(self, payload):
        event_type = payload.get('event_type')
        if event_type not in ('click', 'key', 'drag_and_drop'):
            self.send_json_response(400, {'error': 'Invalid event type'})
            return
        details = payload.get('details')
        if not isinstance(details, dict):
            self.send_json_response(400, {'error': 'Missing or invalid details dictionary'})
            return
        if event_type == 'click':
            pos = details.get('pos')
            if not isinstance(pos, (list, tuple)) or len(pos) != 2:
                self.send_json_response(400, {'error': 'Invalid pos format'})
                return
            btn = details.get('button', 1)
            pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {'pos': pos, 'button': btn}))
            pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, {'pos': pos, 'button': btn}))
            self.send_json_response(202, {'status': 'Accepted'})
        elif event_type == 'key':
            kbd_code = details.get('key_code') or details.get('key')
            if kbd_code is None or not isinstance(kbd_code, int):
                self.send_json_response(400, {'error': 'Invalid key format'})
                return
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, {'key': kbd_code, 'mod': 0, 'unicode': ''}))
            pygame.event.post(pygame.event.Event(pygame.KEYUP, {'key': kbd_code, 'mod': 0}))
            self.send_json_response(202, {'status': 'Accepted'})
        elif event_type == 'drag_and_drop':
            start_pos = details.get('start_pos')
            end_pos = details.get('end_pos')
            if not isinstance(start_pos, (list, tuple)) or len(start_pos) != 2:
                self.send_json_response(400, {'error': 'Invalid start_pos format'})
                return
            if not isinstance(end_pos, (list, tuple)) or len(end_pos) != 2:
                self.send_json_response(400, {'error': 'Invalid end_pos format'})
                return
            steps = min(20, details.get('steps', 5))
            duration = details.get('duration_ms', 100)

            def run_drag():
                pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {'pos': start_pos, 'button': 1}))
                x1, y1 = start_pos
                x2, y2 = end_pos
                for step in range(1, steps + 1):
                    t = step / steps
                    curr_pos = [int(x1 + (x2 - x1) * t), int(y1 + (y2 - y1) * t)]
                    pygame.event.post(pygame.event.Event(pygame.MOUSEMOTION, {'pos': curr_pos, 'buttons': (1, 0, 0), 'rel': (0, 0)}))
                    time.sleep(duration / steps / 1000.0)
                pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, {'pos': end_pos, 'button': 1}))
            threading.Thread(target=run_drag, daemon=True).start()
            self.send_json_response(202, {'status': 'Accepted'})

    def handle_lifecycle(self, payload):
        action = payload.get('action')
        if action not in ('pause', 'resume', 'restart', 'shutdown'):
            self.send_json_response(400, {'error': 'Invalid action'})
            return
        if action == 'pause':
            with self.shared_state.lock:
                self.shared_state.status = 'paused'
        elif action == 'resume':
            with self.shared_state.lock:
                self.shared_state.status = 'running'
        elif action == 'restart':
            with self.shared_state.lock:
                self.shared_state.restart_requested = True
        elif action == 'shutdown':
            with self.shared_state.lock:
                self.shared_state.status = 'shutdown'
        pygame.event.post(pygame.event.Event(LIFECYCLE_EVENT, {'action': action}))
        self.send_json_response(202, {'status': 'Accepted'})

class MyHTTPServer(http.server.HTTPServer):
    allow_reuse_address = True

def start_api_server(host='127.0.0.1', port=8080):
    shared_state = SharedGameState()
    DiagnosticAPIServer.shared_state = shared_state
    server = None
    last_err = None
    for attempt in range(5):
        try:
            server = MyHTTPServer((host, port), DiagnosticAPIServer)
            break
        except OSError as e:
            last_err = e
            time.sleep(0.5)
    if server is None:
        raise last_err
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return (server, shared_state)

def stop_api_server(server):
    if server:
        server.shutdown()
        server.server_close()