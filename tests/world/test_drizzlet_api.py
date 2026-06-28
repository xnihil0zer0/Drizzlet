import urllib.request
import urllib.error
import json
import time
import socket
import pygame
import threading
import os
import sys
import pytest
from unittest.mock import MagicMock, patch
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

def find_free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    return port

@pytest.fixture(scope='session', autouse=True)
def setup_headless_pygame():
    os.environ['SDL_VIDEODRIVER'] = 'dummy'
    pygame.init()
    pygame.display.set_mode((1, 1), pygame.NOFRAME)
    yield
    pygame.quit()

@pytest.fixture
def api_server():
    from drizzlet.drizzlet_api import start_api_server, stop_api_server
    port = find_free_port()
    server, shared_state = start_api_server(port=port)
    time.sleep(0.2)
    yield (server, shared_state, port)
    stop_api_server(server)

def test_oracle_state_endpoint(api_server):
    server, shared_state, port = api_server
    url = f'http://127.0.0.1:{port}/api/state'
    req = urllib.request.Request(url, method='GET')
    with urllib.request.urlopen(req) as resp:
        assert resp.status == 200
        data = json.loads(resp.read().decode('utf-8'))
        assert data == {}
    test_state = {'score': 100, 'stamina': 0.8, 'coordinates': [400, 300]}
    shared_state.update_snapshot(test_state)
    with urllib.request.urlopen(req) as resp:
        assert resp.status == 200
        data = json.loads(resp.read().decode('utf-8'))
        assert data == test_state
    lifecycle_url = f'http://127.0.0.1:{port}/api/lifecycle'
    l_req = urllib.request.Request(lifecycle_url, method='GET')
    with urllib.request.urlopen(l_req) as l_resp:
        assert l_resp.status == 200
        l_data = json.loads(l_resp.read().decode('utf-8'))
        assert l_data.get('status') == 'running'

def test_oracle_input_injection_click(api_server):
    server, shared_state, port = api_server
    pygame.event.clear()
    url = f'http://127.0.0.1:{port}/api/input'
    payload = {'event_type': 'click', 'details': {'pos': [150, 200], 'button': 2}}
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, method='POST', headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req) as resp:
        assert resp.status == 202
    time.sleep(0.1)
    events = pygame.event.get()
    down_events = [e for e in events if e.type == pygame.MOUSEBUTTONDOWN]
    up_events = [e for e in events if e.type == pygame.MOUSEBUTTONUP]
    assert len(down_events) == 1
    assert list(down_events[0].pos) == [150, 200]
    assert down_events[0].button == 2
    assert len(up_events) == 1
    assert list(up_events[0].pos) == [150, 200]
    assert up_events[0].button == 2

def test_oracle_input_injection_key(api_server):
    server, shared_state, port = api_server
    pygame.event.clear()
    url = f'http://127.0.0.1:{port}/api/input'
    payload = {'event_type': 'key', 'details': {'key_code': pygame.K_a}}
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, method='POST', headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req) as resp:
        assert resp.status == 202
    payload_fallback = {'event_type': 'key', 'details': {'key': pygame.K_b}}
    data_fallback = json.dumps(payload_fallback).encode('utf-8')
    req_fallback = urllib.request.Request(url, data=data_fallback, method='POST', headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req_fallback) as resp:
        assert resp.status == 202
    time.sleep(0.1)
    events = pygame.event.get()
    down_events = [e for e in events if e.type == pygame.KEYDOWN]
    up_events = [e for e in events if e.type == pygame.KEYUP]
    assert len(down_events) == 2
    assert down_events[0].key == pygame.K_a
    assert down_events[1].key == pygame.K_b
    assert len(up_events) == 2
    assert up_events[0].key == pygame.K_a
    assert up_events[1].key == pygame.K_b

def test_oracle_input_injection_drag(api_server):
    server, shared_state, port = api_server
    pygame.event.clear()
    url = f'http://127.0.0.1:{port}/api/input'
    payload = {'event_type': 'drag_and_drop', 'details': {'start_pos': [100, 100], 'end_pos': [200, 200], 'steps': 10, 'duration_ms': 50}}
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, method='POST', headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req) as resp:
        assert resp.status == 202
    time.sleep(0.15)
    events = pygame.event.get()
    down_events = [e for e in events if e.type == pygame.MOUSEBUTTONDOWN]
    motion_events = [e for e in events if e.type == pygame.MOUSEMOTION]
    up_events = [e for e in events if e.type == pygame.MOUSEBUTTONUP]
    assert len(down_events) == 1
    assert list(down_events[0].pos) == [100, 100]
    assert len(motion_events) == 10
    assert list(motion_events[-1].pos) == [200, 200]
    for e in motion_events:
        assert e.buttons == (1, 0, 0)
    assert len(up_events) == 1
    assert list(up_events[0].pos) == [200, 200]

def test_oracle_input_injection_drag_step_capping(api_server):
    server, shared_state, port = api_server
    pygame.event.clear()
    url = f'http://127.0.0.1:{port}/api/input'
    payload = {'event_type': 'drag_and_drop', 'details': {'start_pos': [100, 100], 'end_pos': [200, 200], 'steps': 50, 'duration_ms': 10}}
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, method='POST', headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req) as resp:
        assert resp.status == 202
    time.sleep(0.15)
    events = pygame.event.get()
    motion_events = [e for e in events if e.type == pygame.MOUSEMOTION]
    assert len(motion_events) <= 20
    assert len(motion_events) > 0

def test_oracle_lifecycle_pause_resume(api_server):
    server, shared_state, port = api_server
    from drizzlet.drizzlet_api import LIFECYCLE_EVENT
    pygame.event.clear()
    url = f'http://127.0.0.1:{port}/api/lifecycle'
    req = urllib.request.Request(url, data=json.dumps({'action': 'pause'}).encode('utf-8'), method='POST', headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req) as resp:
        assert resp.status == 202
    assert shared_state.status == 'paused'
    req = urllib.request.Request(url, data=json.dumps({'action': 'resume'}).encode('utf-8'), method='POST', headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req) as resp:
        assert resp.status == 202
    assert shared_state.status == 'running'
    req = urllib.request.Request(url, data=json.dumps({'action': 'restart'}).encode('utf-8'), method='POST', headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req) as resp:
        assert resp.status == 202
    assert shared_state.restart_requested is True
    req = urllib.request.Request(url, data=json.dumps({'action': 'shutdown'}).encode('utf-8'), method='POST', headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req) as resp:
        assert resp.status == 202
    assert shared_state.status == 'shutdown'
    time.sleep(0.1)
    events = pygame.event.get()
    lc_events = [e for e in events if e.type == LIFECYCLE_EVENT]
    assert len(lc_events) == 4
    assert lc_events[0].action == 'pause'
    assert lc_events[1].action == 'resume'
    assert lc_events[2].action == 'restart'
    assert lc_events[3].action == 'shutdown'

def test_oracle_config_loading(tmp_path, monkeypatch):
    import json
    import os
    import sys
    if 'main' in sys.modules:
        del sys.modules['main']
    original_exists = os.path.exists
    original_open = open
    simulated_config_content = None

    def mock_exists(path):
        if path == 'drizzlet_config.json':
            return simulated_config_content is not None
        return original_exists(path)

    class MockFile:

        def __init__(self, content):
            self.content = content

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_val, exc_tb):
            pass

        def read(self, *args, **kwargs):
            return self.content

    def mock_open(file, mode='r', *args, **kwargs):
        if file == 'drizzlet_config.json':
            if simulated_config_content is None:
                raise FileNotFoundError()
            return MockFile(simulated_config_content)
        return original_open(file, mode, *args, **kwargs)
    monkeypatch.setattr(os.path, 'exists', mock_exists)
    monkeypatch.setattr('builtins.open', mock_open)
    joint_params = []

    class MockActiveRagdollJoint:

        def __init__(self, current_angle, target_angle, angular_velocity, torque_limit, Kp_max, Kd):
            joint_params.append((Kp_max, Kd))
            raise RuntimeError('stop_main')
    try:
        monkeypatch.setattr('drizzlet.physics.active_ragdoll.ActiveRagdollJoint', MockActiveRagdollJoint)
        monkeypatch.setattr('drizzlet.drizzlet_api.start_api_server', lambda *args, **kwargs: (None, None))
        monkeypatch.setattr('pygame.init', lambda: None)
        monkeypatch.setattr('pygame.display.set_mode', lambda *args, **kwargs: None)
        from main import main
        simulated_config_content = json.dumps({'physics_dt': 0.015, 'kp_max': 180.5, 'kd': 4.5})
        joint_params.clear()
        try:
            main()
        except RuntimeError as e:
            assert str(e) == 'stop_main'
        assert len(joint_params) > 0
        assert joint_params[0] == (180.5, 4.5)
        simulated_config_content = None
        joint_params.clear()
        try:
            main()
        except RuntimeError as e:
            assert str(e) == 'stop_main'
        assert len(joint_params) > 0
        assert joint_params[0] == (150.0, 2.0)
        simulated_config_content = '{malformed json:'
        joint_params.clear()
        try:
            main()
        except RuntimeError as e:
            assert str(e) == 'stop_main'
        assert len(joint_params) > 0
        assert joint_params[0] == (150.0, 2.0)
    finally:
        if 'main' in sys.modules:
            del sys.modules['main']

def test_oracle_full_headless_loop_integration(monkeypatch):
    import os
    import time
    import threading
    import sys
    if 'main' in sys.modules:
        del sys.modules['main']
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setattr(sys, 'exit', lambda *args: None)
    free_port = find_free_port()
    from drizzlet.drizzlet_api import start_api_server as original_start_api_server, stop_api_server
    api_server_instance = None
    api_server_lock = threading.Lock()

    def patched_start_api_server(host='127.0.0.1', port=8080):
        nonlocal api_server_instance
        server, shared_state = original_start_api_server(host=host, port=free_port)
        with api_server_lock:
            api_server_instance = server
        return (server, shared_state)
    monkeypatch.setattr('drizzlet.drizzlet_api.start_api_server', patched_start_api_server)
    from main import main
    main_thread = threading.Thread(target=main, daemon=True)
    main_thread.start()
    time.sleep(0.5)
    try:
        url = f'http://127.0.0.1:{free_port}/api/state'
        req = urllib.request.Request(url, method='GET')
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            state = json.loads(resp.read().decode('utf-8'))
            assert state.get('status') == 'running'
            assert state.get('current_screen') == 0
        lc_url = f'http://127.0.0.1:{free_port}/api/lifecycle'
        req_pause = urllib.request.Request(lc_url, data=json.dumps({'action': 'pause'}).encode('utf-8'), method='POST', headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req_pause) as resp:
            assert resp.status == 202
        time.sleep(0.1)
        with urllib.request.urlopen(req) as resp:
            state = json.loads(resp.read().decode('utf-8'))
            assert state.get('status') == 'paused'
        req_resume = urllib.request.Request(lc_url, data=json.dumps({'action': 'resume'}).encode('utf-8'), method='POST', headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req_resume) as resp:
            assert resp.status == 202
        time.sleep(0.1)
        with urllib.request.urlopen(req) as resp:
            state = json.loads(resp.read().decode('utf-8'))
            assert state.get('status') == 'running'
        inp_url = f'http://127.0.0.1:{free_port}/api/input'
        req_click = urllib.request.Request(inp_url, data=json.dumps({'event_type': 'click', 'details': {'pos': [100, 100]}}).encode('utf-8'), method='POST', headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req_click) as resp:
            assert resp.status == 202
        req_shutdown = urllib.request.Request(lc_url, data=json.dumps({'action': 'shutdown'}).encode('utf-8'), method='POST', headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req_shutdown) as resp:
            assert resp.status == 202
    finally:
        main_thread.join(timeout=2.0)
        assert not main_thread.is_alive()
        with api_server_lock:
            if api_server_instance:
                stop_api_server(api_server_instance)
        if 'main' in sys.modules:
            del sys.modules['main']

def test_oracle_state_schema_properties():
    from drizzlet.drizzlet_api import SharedGameState
    state = SharedGameState()
    assert state.get_snapshot() == '{}'
    test_snapshot = {'status': 'running', 'current_screen': 2, 'active_ui_elements': ['Active Ragdoll Simulation', 'Stamina Bar HUD'], 'score': 10, 'stamina': 0.75, 'player_position': [12.5, 45.0], 'particle_count': 6}
    state.update_snapshot(test_snapshot)
    loaded = json.loads(state.get_snapshot())
    assert isinstance(loaded.get('status'), str)
    assert loaded.get('status') in ('running', 'paused', 'shutdown')
    assert isinstance(loaded.get('current_screen'), int)
    assert 0 <= loaded.get('current_screen') <= 2
    assert isinstance(loaded.get('active_ui_elements'), list)
    for element in loaded.get('active_ui_elements'):
        assert isinstance(element, str)
    assert isinstance(loaded.get('score'), int)
    assert isinstance(loaded.get('stamina'), (int, float))
    assert 0.0 <= loaded.get('stamina') <= 1.0
    assert isinstance(loaded.get('player_position'), list)
    assert len(loaded.get('player_position')) == 2
    assert all((isinstance(coord, (int, float)) for coord in loaded.get('player_position')))
    assert isinstance(loaded.get('particle_count'), int)
    assert loaded.get('particle_count') >= 0

def test_oracle_unclean_restart_recovery():
    from drizzlet.drizzlet_api import start_api_server, stop_api_server
    port = find_free_port()
    server1, state1 = start_api_server(port=port)
    time.sleep(0.1)
    state1.restart_requested = True
    stop_api_server(server1)
    server2, state2 = start_api_server(port=port)
    try:
        assert state2 is not None
        assert state2.restart_requested is False
    finally:
        stop_api_server(server2)

def test_oracle_empty_payload_rejection(api_server):
    server, shared_state, port = api_server

    def assert_post_status(path, payload, expected_status):
        url = f'http://127.0.0.1:{port}{path}'
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, method='POST', headers={'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req) as resp:
                assert resp.status == expected_status
        except urllib.error.HTTPError as e:
            assert e.code == expected_status
    url = f'http://127.0.0.1:{port}/api/input'
    req = urllib.request.Request(url, data=b'{malformed', method='POST', headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req) as resp:
            assert False, 'Should have failed with 400'
    except urllib.error.HTTPError as e:
        assert e.code == 400
    assert_post_status('/api/input', {}, 400)
    assert_post_status('/api/input', {'event_type': 'hover', 'details': {}}, 400)
    assert_post_status('/api/input', {'event_type': 'click'}, 400)
    assert_post_status('/api/input', {'event_type': 'click', 'details': 'not a dict'}, 400)
    assert_post_status('/api/input', {'event_type': 'click', 'details': {'pos': [1]}}, 400)
    assert_post_status('/api/input', {'event_type': 'click', 'details': {'pos': '1,2'}}, 400)
    assert_post_status('/api/input', {'event_type': 'key', 'details': {'key_code': 'not-int'}}, 400)
    assert_post_status('/api/input', {'event_type': 'drag_and_drop', 'details': {'start_pos': [1, 2], 'end_pos': [3]}}, 400)
    assert_post_status('/api/lifecycle', {'action': 'sleep'}, 400)
    req_404 = urllib.request.Request(f'http://127.0.0.1:{port}/api/nonexistent', method='GET')
    try:
        with urllib.request.urlopen(req_404) as resp:
            assert False, 'Should have failed with 404'
    except urllib.error.HTTPError as e:
        assert e.code == 404
    req_post_404 = urllib.request.Request(f'http://127.0.0.1:{port}/api/nonexistent', data=b'{}', method='POST')
    try:
        with urllib.request.urlopen(req_post_404) as resp:
            assert False, 'Should have failed with 404'
    except urllib.error.HTTPError as e:
        assert e.code == 404

def test_oracle_thread_safety_lock_verification():
    from drizzlet.drizzlet_api import SharedGameState
    state = SharedGameState()
    mock_lock = MagicMock()
    state.lock = mock_lock
    state.update_snapshot({'test': 123})
    assert mock_lock.__enter__.call_count == 1
    assert mock_lock.__exit__.call_count == 1
    state.get_snapshot()
    assert mock_lock.__enter__.call_count == 2
    assert mock_lock.__exit__.call_count == 2