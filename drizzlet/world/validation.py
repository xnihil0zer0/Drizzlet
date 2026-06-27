import heapq
from typing import List, Dict, Any, Tuple, Optional, Set

def normalize_val(val):
    while True:
        if isinstance(val, (list, tuple, set)):
            if len(val) == 1:
                val = next(iter(val))
            elif isinstance(val, tuple):
                return tuple((normalize_val(x) for x in val))
            elif isinstance(val, set):
                return {normalize_val(x) for x in val}
            else:
                return [normalize_val(x) for x in val]
        elif isinstance(val, dict):
            return {normalize_val(k): normalize_val(v) for k, v in val.items()}
        else:
            break
    return val

def should_unwrap_grid(grid):
    if not isinstance(grid, (list, tuple, set)) or len(grid) != 1:
        return False
    inner = next(iter(grid))
    if not isinstance(inner, (list, tuple, set)):
        return False
    if any((isinstance(x, (list, tuple, set)) for x in inner)):
        return True
    return False

def parse_grid(grid):
    while should_unwrap_grid(grid):
        grid = next(iter(grid))
    if not isinstance(grid, (list, tuple, set)):
        return [[normalize_val(grid)]]
    normalized_grid = []
    for row in grid:
        if not isinstance(row, (list, tuple, set)):
            normalized_grid.append([normalize_val(row)])
        else:
            normalized_row = []
            for cell in row:
                normalized_row.append(normalize_val(cell))
            normalized_grid.append(normalized_row)
    return normalized_grid

def parse_coordinate_2d(coord):
    if coord is None:
        return (0, 0)
    normalized = normalize_val(coord)
    if isinstance(normalized, dict):
        r = None
        for k in ('r', 'row', 'y'):
            if k in normalized:
                r = normalized[k]
                break
        c = None
        for k in ('c', 'col', 'x'):
            if k in normalized:
                c = normalized[k]
                break
        if r is not None and c is not None:
            return (int(c), int(r))
        values = list(normalized.values())
        if len(values) >= 2:
            return (int(values[0]), int(values[1]))
        elif len(values) == 1:
            return (int(values[0]), 0)
        else:
            return (0, 0)
    if isinstance(normalized, (list, tuple, set)):
        lst = list(normalized)
    else:
        lst = [normalized]
    if not lst:
        return (0, 0)
    if len(lst) == 1:
        return (int(lst[0]), 0)
    return (int(lst[0]), int(lst[1]))

def parse_agents(agents_input):
    if agents_input is None:
        return []

    def is_agent_rep(item):
        if isinstance(item, dict):
            return True
        if isinstance(item, (list, tuple)) and len(item) == 3:
            if any((isinstance(x, dict) for x in item)):
                return False
            return True
        return False
    agents_list = []
    while isinstance(agents_input, (list, tuple, set)) and len(agents_input) == 1 and (not is_agent_rep(agents_input[0] if isinstance(agents_input, list) else next(iter(agents_input)))):
        agents_input = next(iter(agents_input))
    if is_agent_rep(agents_input):
        agents_list = [agents_input]
    elif isinstance(agents_input, (list, tuple, set)):
        agents_list = list(agents_input)
    else:
        agents_list = [agents_input]
    parsed_agents = []
    for agent in agents_list:
        if agent is None:
            continue
        start, goal, species = (None, None, None)
        if isinstance(agent, dict):
            normalized_agent = {str(k).lower().strip(): v for k, v in agent.items()}
            for k in ('start', 'start_pos', 'source', 'from'):
                if k in normalized_agent:
                    start = normalized_agent[k]
                    break
            for k in ('goal', 'goal_pos', 'target', 'to', 'destination'):
                if k in normalized_agent:
                    goal = normalized_agent[k]
                    break
            for k in ('species', 'type', 'species_type', 'name', 'class'):
                if k in normalized_agent:
                    species = normalized_agent[k]
                    break
        elif isinstance(agent, (list, tuple)) and len(agent) == 3:
            start, goal, species = (agent[0], agent[1], agent[2])
        elif isinstance(agent, (list, tuple)) and len(agent) == 2:
            start, goal = (agent[0], agent[1])
        else:
            start = agent
        start_coord = parse_coordinate_2d(start)
        goal_coord = parse_coordinate_2d(goal)
        species_name = str(normalize_val(species)) if species is not None else ''
        parsed_agents.append({'start': start_coord, 'goal': goal_coord, 'species': species_name})
    return parsed_agents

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
            if y + 1 < height and get_tile_type(grid, x, y + 1) in ('solid', 'destructible'):
                has_valid_locomotion = True
        if 'ceiling climbing' in capabilities_set or 'ceiling_climbing' in capabilities_set:
            if y - 1 >= 0 and get_tile_type(grid, x, y - 1) in ('solid', 'destructible'):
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

def validate_level_solvability(grid, agents=None, locomotion_specs=None) -> bool:
    try:
        grid = parse_grid(grid)
        agents = parse_agents(agents)
        if not agents:
            return True
        normalized_specs = {}
        if locomotion_specs:
            locomotion_specs = normalize_val(locomotion_specs)
            if isinstance(locomotion_specs, dict):
                for k, v in locomotion_specs.items():
                    k_str = str(k).strip()
                    if isinstance(v, str):
                        caps_list = [v]
                    elif isinstance(v, (list, tuple, set)):
                        caps_list = []
                        for item in v:
                            if isinstance(item, str):
                                caps_list.append(item)
                            elif isinstance(item, dict):
                                for dict_k, dict_v in item.items():
                                    if dict_v is not False and dict_v is not None:
                                        caps_list.append(str(dict_k))
                            else:
                                caps_list.append(str(item))
                    elif isinstance(v, dict):
                        caps_list = []
                        for dict_k, dict_v in v.items():
                            if dict_v is not False and dict_v is not None:
                                caps_list.append(str(dict_k))
                    else:
                        caps_list = [str(v)]
                    normalized_specs[k_str] = caps_list
        agent_capabilities = []
        for agent in agents:
            species = agent.get('species')
            caps = []
            if species:
                species_lower = species.lower().strip()
                for k, v in normalized_specs.items():
                    if k.lower().strip() == species_lower:
                        caps = v
                        break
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
    except Exception:
        return False