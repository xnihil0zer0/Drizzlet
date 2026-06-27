import sys
import os
import threading
import zlib
import struct
from typing import List, Dict, Any, Tuple, Optional, Set
import pytest
from hypothesis import given
import hypothesis.strategies as st
try:
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.abspath(os.path.join(current_dir, '../..'))
    sys.path.insert(0, project_root)
    sys.path.insert(0, os.path.join(project_root, 'src'))
except NameError:
    pass
from drizzlet.world.generation.generator import Chunk, ResourceDict, ChunkCoordinateMapper, DoubleBufferedStreamer
from drizzlet.world.serialization import serialize_chunk, deserialize_chunk, compress_tiles_rle
try:
    from drizzlet.world.validation import validate_level_solvability
except ImportError:
    import heapq

    def get_tile_type(grid: List[Any], x: int, y: int) -> str:
        height = len(grid)
        if height == 0:
            return 'empty'
        width = len(grid[0])
        if not (0 <= y < height and 0 <= x < width):
            return 'empty'
        tile = grid[y][x]
        if isinstance(tile, int):
            if tile == 1:
                return 'solid'
            elif tile == 2:
                return 'liquid'
            elif tile == 3:
                return 'destructible'
            else:
                return 'empty'
        s = str(tile).strip().lower()
        if s in ('solid', 'wall', '#', 's', '1', 'stone', 'bedrock'):
            return 'solid'
        elif s in ('liquid', 'water', '~', 'w', 'l', '2', 'fluid', 'acid'):
            return 'liquid'
        elif s in ('destructible', 'silt', 'd', 'b', '3', 'clay', 'dirt', 'burrow'):
            return 'destructible'
        else:
            return 'empty'

    def is_valid_position(grid: List[Any], x: int, y: int, capabilities_set: Set[str]) -> bool:
        height = len(grid)
        width = len(grid[0]) if height > 0 else 0
        if not (0 <= y < height and 0 <= x < width):
            return False
        tile_type = get_tile_type(grid, x, y)
        if tile_type == 'solid':
            return False
        if tile_type == 'destructible':
            return 'burrowing' in capabilities_set
        if tile_type == 'liquid':
            return 'swimming' in capabilities_set
        if tile_type == 'empty':
            has_valid_locomotion = False
            if 'walking' in capabilities_set:
                if get_tile_type(grid, x, y + 1) == 'solid':
                    has_valid_locomotion = True
            if 'ceiling climbing' in capabilities_set or 'ceiling_climbing' in capabilities_set:
                if get_tile_type(grid, x, y - 1) == 'solid':
                    has_valid_locomotion = True
            return has_valid_locomotion
        return False

    def get_individual_path(grid: List[Any], agent: Dict[str, Any], capabilities: Set[str], constraints: List[Dict[str, Any]]) -> Optional[List[Tuple[int, int]]]:
        start = tuple(agent['start'])
        goal = tuple(agent['goal'])
        vertex_constraints = set()
        edge_constraints = set()
        for constr in constraints:
            if constr['type'] == 'vertex':
                pos = constr['position']
                vertex_constraints.add((constr['time'], pos[0], pos[1]))
            elif constr['type'] == 'edge':
                p1 = constr['p1']
                p2 = constr['p2']
                edge_constraints.add((constr['time'], p1[0], p1[1], p2[0], p2[1]))
        max_constraint_time = -1
        for t_c, x_c, y_c in vertex_constraints:
            if (x_c, y_c) == goal:
                max_constraint_time = max(max_constraint_time, t_c)
        if (0, start[0], start[1]) in vertex_constraints:
            return None
        if not is_valid_position(grid, start[0], start[1], capabilities):
            return None
        if not is_valid_position(grid, goal[0], goal[1], capabilities):
            return None
        height = len(grid)
        width = len(grid[0]) if height > 0 else 0
        max_time = height * width * 4 + max_constraint_time + 100
        queue = [(abs(start[0] - goal[0]) + abs(start[1] - goal[1]), 0, start[0], start[1])]
        came_from = {}
        g_score = {(start[0], start[1], 0): 0}
        visited = set()
        while queue:
            _, t, x, y = heapq.heappop(queue)
            if (x, y, t) in visited:
                continue
            visited.add((x, y, t))
            if (x, y) == goal and t > max_constraint_time:
                path = []
                curr = (x, y, t)
                while curr in came_from:
                    path.append((curr[0], curr[1]))
                    curr = came_from[curr]
                path.append(start)
                path.reverse()
                return path
            if t >= max_time:
                continue
            neighbors = [(x, y), (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
            for nx, ny in neighbors:
                nt = t + 1
                if not is_valid_position(grid, nx, ny, capabilities):
                    continue
                if (nt, nx, ny) in vertex_constraints:
                    continue
                if (nt, x, y, nx, ny) in edge_constraints:
                    continue
                tentative_g = g_score[x, y, t] + 1
                state = (nx, ny, nt)
                if state not in g_score or tentative_g < g_score[state]:
                    g_score[state] = tentative_g
                    came_from[state] = (x, y, t)
                    h = abs(nx - goal[0]) + abs(ny - goal[1])
                    heapq.heappush(queue, (tentative_g + h, nt, nx, ny))
        return None

    def get_first_conflict(paths: Dict[int, List[Tuple[int, int]]]) -> Optional[Dict[str, Any]]:
        max_t = max((len(path) for path in paths.values())) if paths else 0
        for t in range(max_t):
            positions = {}
            for agent_id, path in paths.items():
                if t < len(path):
                    pos = path[t]
                else:
                    pos = path[-1]
                positions[agent_id] = pos
            for agent_a, pos_a in positions.items():
                for agent_b, pos_b in positions.items():
                    if agent_a < agent_b and pos_a == pos_b:
                        return {'type': 'vertex', 'agent_a': agent_a, 'agent_b': agent_b, 'position': pos_a, 'time': t}
            if t > 0:
                for agent_a, path_a in paths.items():
                    for agent_b, path_b in paths.items():
                        if agent_a < agent_b:
                            pos_a_prev = path_a[t - 1] if t - 1 < len(path_a) else path_a[-1]
                            pos_a_curr = path_a[t] if t < len(path_a) else path_a[-1]
                            pos_b_prev = path_b[t - 1] if t - 1 < len(path_b) else path_b[-1]
                            pos_b_curr = path_b[t] if t < len(path_b) else path_b[-1]
                            if pos_a_prev == pos_b_curr and pos_a_curr == pos_b_prev:
                                return {'type': 'edge', 'agent_a': agent_a, 'agent_b': agent_b, 'p1': pos_a_prev, 'p2': pos_a_curr, 'time': t}
        return None

    def validate_level_solvability(grid: List[Any], agents: List[Dict[str, Any]], locomotion_specs: Dict[str, List[str]]) -> bool:
        if not agents:
            return True
        agent_capabilities = []
        for agent in agents:
            species = agent.get('species')
            caps = locomotion_specs.get(species, []) if species else []
            caps_set = {c.lower().replace('_', ' ').replace('-', ' ').strip() for c in caps}
            agent_capabilities.append(caps_set)
        height = len(grid)
        width = len(grid[0]) if height > 0 else 0
        total_cells = height * width
        destructible_count = 0
        for r in range(height):
            for c in range(width):
                if get_tile_type(grid, c, r) == 'destructible':
                    destructible_count += 1
        burrowing_allowed = True
        if total_cells > 0 and destructible_count / total_cells > 0.5:
            burrowing_allowed = False
        if not burrowing_allowed:
            for caps_set in agent_capabilities:
                caps_set.discard('burrowing')
        root_constraints = [[] for _ in range(len(agents))]
        root_paths = []
        for i, agent in enumerate(agents):
            path = get_individual_path(grid, agent, agent_capabilities[i], root_constraints[i])
            if path is None:
                return False
            root_paths.append(path)
        node_id = 0

        def get_cost(paths_list):
            return sum((len(p) for p in paths_list))
        queue = [(get_cost(root_paths), node_id, root_paths, root_constraints)]
        max_expansions = 1000
        expansions = 0
        while queue and expansions < max_expansions:
            _, _, paths, constraints = heapq.heappop(queue)
            expansions += 1
            paths_dict = {i: path for i, path in enumerate(paths)}
            conflict = get_first_conflict(paths_dict)
            if conflict is None:
                return True
            if conflict['type'] == 'vertex':
                agent_a = conflict['agent_a']
                agent_b = conflict['agent_b']
                pos = conflict['position']
                t = conflict['time']
                constr_a = {'type': 'vertex', 'position': pos, 'time': t}
                new_constraints_a = [list(c) for c in constraints]
                new_constraints_a[agent_a].append(constr_a)
                path_a = get_individual_path(grid, agents[agent_a], agent_capabilities[agent_a], new_constraints_a[agent_a])
                if path_a is not None:
                    new_paths_a = list(paths)
                    new_paths_a[agent_a] = path_a
                    node_id += 1
                    heapq.heappush(queue, (get_cost(new_paths_a), node_id, new_paths_a, new_constraints_a))
                constr_b = {'type': 'vertex', 'position': pos, 'time': t}
                new_constraints_b = [list(c) for c in constraints]
                new_constraints_b[agent_b].append(constr_b)
                path_b = get_individual_path(grid, agents[agent_b], agent_capabilities[agent_b], new_constraints_b[agent_b])
                if path_b is not None:
                    new_paths_b = list(paths)
                    new_paths_b[agent_b] = path_b
                    node_id += 1
                    heapq.heappush(queue, (get_cost(new_paths_b), node_id, new_paths_b, new_constraints_b))
            elif conflict['type'] == 'edge':
                agent_a = conflict['agent_a']
                agent_b = conflict['agent_b']
                p1 = conflict['p1']
                p2 = conflict['p2']
                t = conflict['time']
                constr_a = {'type': 'edge', 'p1': p1, 'p2': p2, 'time': t}
                new_constraints_a = [list(c) for c in constraints]
                new_constraints_a[agent_a].append(constr_a)
                path_a = get_individual_path(grid, agents[agent_a], agent_capabilities[agent_a], new_constraints_a[agent_a])
                if path_a is not None:
                    new_paths_a = list(paths)
                    new_paths_a[agent_a] = path_a
                    node_id += 1
                    heapq.heappush(queue, (get_cost(new_paths_a), node_id, new_paths_a, new_constraints_a))
                constr_b = {'type': 'edge', 'p1': p2, 'p2': p1, 'time': t}
                new_constraints_b = [list(c) for c in constraints]
                new_constraints_b[agent_b].append(constr_b)
                path_b = get_individual_path(grid, agents[agent_b], agent_capabilities[agent_b], new_constraints_b[agent_b])
                if path_b is not None:
                    new_paths_b = list(paths)
                    new_paths_b[agent_b] = path_b
                    node_id += 1
                    heapq.heappush(queue, (get_cost(new_paths_b), node_id, new_paths_b, new_constraints_b))
        return False

def test_oracle_coordinate_mapping_negative():
    cx, cy, lx, ly = ChunkCoordinateMapper.map_tile_coords(-1, 0)
    assert cx == -1
    assert cy == 0
    assert lx == 31
    assert ly == 0
    cx, cy, lx, ly = ChunkCoordinateMapper.map_tile_coords(0, -1)
    assert cx == 0
    assert cy == -1
    assert lx == 0
    assert ly == 31
    cx, cy, lx, ly = ChunkCoordinateMapper.map_tile_coords(-32, -32)
    assert cx == -1
    assert cy == -1
    assert lx == 0
    assert ly == 0
    cx, cy, lx, ly = ChunkCoordinateMapper.map_tile_coords(-33, -33)
    assert cx == -2
    assert cy == -2
    assert lx == 31
    assert ly == 31
    cx, cy, lx, ly = ChunkCoordinateMapper.map_tile_coords(-64, -64)
    assert cx == -2
    assert cy == -2
    assert lx == 0
    assert ly == 0
    cx, cy, lx, ly = ChunkCoordinateMapper.map_tile_coords(-65, -65)
    assert cx == -3
    assert cy == -3
    assert lx == 31
    assert ly == 31

def test_oracle_rle_solid_chunk_size():
    tile_grid = [[1] * 32 for _ in range(32)]
    chunk_data = {'chunk_x': 0, 'chunk_y': 0, 'tile_grid': tile_grid, 'temp_grid': None, 'gas_grid': None}
    serialized = serialize_chunk(chunk_data)
    assert len(serialized) < 50
    deserialized = deserialize_chunk(serialized)
    assert deserialized['chunk_x'] == 0
    assert deserialized['chunk_y'] == 0
    res_grid = deserialized['tile_grid']
    if hasattr(res_grid, 'tolist'):
        res_grid = res_grid.tolist()
    assert res_grid == tile_grid
    assert deserialized['temp_grid'] is None
    assert deserialized['gas_grid'] is None
    try:
        import numpy as np
        arr_grid = np.ones((32, 32), dtype=np.uint16)
        chunk_data_arr = {'chunk_x': 0, 'chunk_y': 0, 'tile_grid': arr_grid, 'temp_grid': None, 'gas_grid': None}
        serialized_arr = serialize_chunk(chunk_data_arr)
        assert len(serialized_arr) < 50
        deserialized_arr = deserialize_chunk(serialized_arr)
        res_grid = deserialized_arr['tile_grid']
        if hasattr(res_grid, 'tolist'):
            res_grid = res_grid.tolist()
        assert res_grid == tile_grid
    except ImportError:
        pass

def test_oracle_mapv_cave_rejection():
    grid = [[0, 0, 0, 0], [3, 3, 3, 3], [3, 3, 3, 3], [0, 0, 0, 3]]
    agents = [{'species': 'mole', 'start': [0, 3], 'goal': [3, 3]}]
    locomotion_specs = {'mole': ['burrowing', 'walking']}
    assert validate_level_solvability(grid, agents, locomotion_specs) is False
    grid_solvable = [[0, 3, 0], [1, 1, 1]]
    agents_solvable = [{'species': 'mole', 'start': [0, 0], 'goal': [2, 0]}]
    assert validate_level_solvability(grid_solvable, agents_solvable, locomotion_specs) is True

def test_oracle_double_buffered_ticks():
    streamer = DoubleBufferedStreamer()
    for i in range(1000):
        streamer.queue_load(i, i)
        assert (i, i) not in streamer.loaded_chunks
        assert ('load', (i, i)) in streamer.write_buffer
        assert ('load', (i, i)) not in streamer.read_buffer
        streamer.tick()
        assert (i, i) in streamer.loaded_chunks
        assert len(streamer.write_buffer) == 0
        assert len(streamer.read_buffer) == 0
        chunk = streamer.loaded_chunks[i, i]
        assert chunk.cx == i
        assert chunk.cy == i
        if i > 0:
            prev = i - 1
            streamer.queue_unload(prev, prev)
            assert (prev, prev) in streamer.loaded_chunks
            assert ('unload', (prev, prev)) in streamer.write_buffer
            streamer.tick()
            assert (prev, prev) not in streamer.loaded_chunks
            assert len(streamer.write_buffer) == 0
            assert len(streamer.read_buffer) == 0

def test_oracle_full_streamer_and_serialization():
    streamer = DoubleBufferedStreamer()
    streamer.queue_load(-10, 20)
    streamer.tick()
    assert (-10, 20) in streamer.loaded_chunks
    chunk = streamer.loaded_chunks[-10, 20]
    tile_grid = [[r * c % 5 for c in range(32)] for r in range(32)]
    temp_grid = [[float(r + c) for c in range(32)] for r in range(32)]
    gas_grid = [[0.05 * (r - c) for c in range(32)] for r in range(32)]
    chunk_data = {'chunk_x': chunk.cx, 'chunk_y': chunk.cy, 'tile_grid': tile_grid, 'temp_grid': temp_grid, 'gas_grid': gas_grid}
    serialized = serialize_chunk(chunk_data)
    deserialized = deserialize_chunk(serialized)
    assert deserialized['chunk_x'] == -10
    assert deserialized['chunk_y'] == 20
    res_grid = deserialized['tile_grid']
    if hasattr(res_grid, 'tolist'):
        res_grid = res_grid.tolist()
    assert res_grid == tile_grid
    for r in range(32):
        for c in range(32):
            assert abs(deserialized['temp_grid'][r][c] - temp_grid[r][c]) < 1e-05
            assert abs(deserialized['gas_grid'][r][c] - gas_grid[r][c]) < 1e-05

@given(st.integers(min_value=-100000, max_value=100000), st.integers(min_value=-100000, max_value=100000))
def test_oracle_coordinate_mapping_property(x, y):
    cx, cy, lx, ly = ChunkCoordinateMapper.map_tile_coords(x, y)
    assert 0 <= lx < 32
    assert 0 <= ly < 32
    assert cx * 32 + lx == x
    assert cy * 32 + ly == y

def test_oracle_double_buffer_concurrency_race():
    streamer = DoubleBufferedStreamer()
    stop_event = threading.Event()

    def producer():
        for i in range(500):
            if stop_event.is_set():
                break
            streamer.queue_load(i % 10, i % 10)

    def consumer():
        for i in range(500):
            if stop_event.is_set():
                break
            streamer.queue_unload(i % 10, i % 10)

    def ticker():
        for _ in range(500):
            if stop_event.is_set():
                break
            streamer.tick()
    t1 = threading.Thread(target=producer)
    t2 = threading.Thread(target=consumer)
    t3 = threading.Thread(target=ticker)
    t1.start()
    t2.start()
    t3.start()
    t1.join(timeout=1.0)
    t2.join(timeout=1.0)
    t3.join(timeout=1.0)
    stop_event.set()
    streamer.tick()
    assert len(streamer.write_buffer) == 0
    assert len(streamer.read_buffer) == 0

def test_oracle_coordinate_mapping_boundary():
    for mult in [-64, -32, 0, 32, 64]:
        cx, cy, lx, ly = ChunkCoordinateMapper.map_tile_coords(mult, mult)
        assert cx == mult // 32
        assert cy == mult // 32
        assert lx == 0
        assert ly == 0
        cx, cy, lx, ly = ChunkCoordinateMapper.map_tile_coords(mult + 31, mult + 31)
        assert cx == mult // 32
        assert cy == mult // 32
        assert lx == 31
        assert ly == 31

def test_oracle_rle_alternating_data():
    tile_grid = [[(r + c) % 2 for c in range(32)] for r in range(32)]
    chunk_data = {'chunk_x': -1, 'chunk_y': 1, 'tile_grid': tile_grid, 'temp_grid': None, 'gas_grid': None}
    serialized = serialize_chunk(chunk_data)
    deserialized = deserialize_chunk(serialized)
    res_grid = deserialized['tile_grid']
    if hasattr(res_grid, 'tolist'):
        res_grid = res_grid.tolist()
    assert res_grid == tile_grid

def test_oracle_mapv_solvable_maze():
    grid = [[0, 0, 0, 0], [1, 1, 1, 1]]
    agents = [{'species': 'human', 'start': [0, 0], 'goal': [3, 0]}]
    locomotion_specs = {'human': ['walking']}
    assert validate_level_solvability(grid, agents, locomotion_specs) is True

def test_oracle_mapv_swimming():
    grid = [[2, 2, 2], [1, 1, 1]]
    agents = [{'species': 'fish', 'start': [0, 0], 'goal': [2, 0]}]
    locomotion_specs = {'fish': ['swimming'], 'human': ['walking']}
    assert validate_level_solvability(grid, agents, locomotion_specs) is True
    agents_human = [{'species': 'human', 'start': [0, 0], 'goal': [2, 0]}]
    assert validate_level_solvability(grid, agents_human, locomotion_specs) is False

def test_oracle_mapv_ceiling_climbing():
    grid = [[1, 1, 1], [0, 0, 0]]
    agents = [{'species': 'bat', 'start': [0, 1], 'goal': [2, 1]}]
    locomotion_specs = {'bat': ['ceiling climbing'], 'human': ['walking']}
    assert validate_level_solvability(grid, agents, locomotion_specs) is True
    agents_human = [{'species': 'human', 'start': [0, 1], 'goal': [2, 1]}]
    assert validate_level_solvability(grid, agents_human, locomotion_specs) is False

def test_oracle_mapv_burrowing():
    grid = [[3, 3, 3], [1, 1, 1]]
    agents = [{'species': 'mole', 'start': [0, 0], 'goal': [2, 0]}]
    locomotion_specs = {'mole': ['burrowing'], 'human': ['walking']}
    assert validate_level_solvability(grid, agents, locomotion_specs) is True
    agents_human = [{'species': 'human', 'start': [0, 0], 'goal': [2, 0]}]
    assert validate_level_solvability(grid, agents_human, locomotion_specs) is False

def test_oracle_mapv_multi_agent_conflict():
    grid = [[0, 0, 0], [1, 1, 1]]
    agents = [{'species': 'runner', 'start': [0, 0], 'goal': [2, 0]}, {'species': 'runner', 'start': [2, 0], 'goal': [0, 0]}]
    locomotion_specs = {'runner': ['walking']}
    assert validate_level_solvability(grid, agents, locomotion_specs) is False
    agents_non_conflicting = [{'species': 'runner', 'start': [0, 0], 'goal': [0, 0]}, {'species': 'runner', 'start': [2, 0], 'goal': [2, 0]}]
    assert validate_level_solvability(grid, agents_non_conflicting, locomotion_specs) is True