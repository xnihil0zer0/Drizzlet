import heapq
from typing import List
from typing import Dict
from typing import Any
from typing import Tuple
from typing import Optional
from typing import Set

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
    while isinstance(grid, (list, tuple, set)) and len(grid) == 1:
        inner = next(iter(grid))
        if isinstance(inner, (list, tuple, set)):
            grid = inner
        else:
            break
    if not isinstance(grid, (list, tuple, set)):
        return [[normalize_val(grid)]]
    normalized_grid = []
    for row in grid:
        if not isinstance(row, (list, tuple, set, str)):
            normalized_grid.append([normalize_val(row)])
        elif isinstance(row, str):
            normalized_grid.append(list(row))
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

def get_tile_type(tile):
    if tile is None:
        return 'empty'
    tile = normalize_val(tile)
    if isinstance(tile, dict):
        lower_fields = {k.lower(): v for k, v in tile.items() if isinstance(k, str)}
        for field_name in ('type', 'name', 'char', 'value', 'tile', 'id', 'kind'):
            val = lower_fields.get(field_name)
            if val is not None:
                return get_tile_type(val)
    if isinstance(tile, (list, tuple)):
        if len(tile) > 0:
            return get_tile_type(tile[0])
    if not isinstance(tile, (int, float, str, list, tuple, dict)):
        for prop in ('type', 'name', 'char', 'value', 'tile', 'id', 'kind'):
            for attr in (prop, prop.capitalize(), prop.upper()):
                if hasattr(tile, attr):
                    val = getattr(tile, attr)
                    if val is not None:
                        return get_tile_type(val)
    if isinstance(tile, (int, float)):
        tile_int = int(round(tile))
        if tile_int == 1:
            return 'solid'
        elif tile_int == 2:
            return 'liquid'
        elif tile_int == 3:
            return 'destructible'
        else:
            return 'empty'
    if isinstance(tile, str):
        t_lower = tile.lower().strip()
        if t_lower in ('#', 'solid', 'wall', 'ground', 'g', 's', 'stone', 'rock', '1'):
            return 'solid'
        elif t_lower in ('~', 'l', 'w', 'liquid', 'water', 'swimming', '2'):
            return 'liquid'
        elif t_lower in ('d', 'b', 'destructible', 'burrow', 'dirt', 'brick', '3'):
            return 'destructible'
        elif t_lower in ('.', ' ', 'empty', 'air', 'a', 'e', '0'):
            return 'empty'
        else:
            if any((w in t_lower for w in ('wall', 'solid', 'ground', 'stone', 'rock'))):
                return 'solid'
            if any((w in t_lower for w in ('water', 'liquid', 'swim'))):
                return 'liquid'
            if any((w in t_lower for w in ('destructible', 'dirt', 'burrow', 'brick'))):
                return 'destructible'
            return 'empty'
    return 'empty'

def is_valid_position(grid: List[Any], x: int, y: int, capabilities_set: Any) -> bool:
    height = len(grid)
    width = len(grid[0]) if height > 0 else 0
    if not (0 <= y < height and 0 <= x < width):
        return False
    tile_type = get_tile_type(grid[y][x])
    caps = set()
    if isinstance(capabilities_set, (set, list, tuple)):
        for c in capabilities_set:
            caps.add(str(c).lower().replace('_', ' ').replace('-', ' ').strip())
    elif capabilities_set:
        caps.add(str(capabilities_set).lower().replace('_', ' ').replace('-', ' ').strip())
    if tile_type == 'solid':
        return False
    if tile_type == 'destructible':
        return 'burrowing' in caps
    if tile_type == 'liquid':
        return 'swimming' in caps
    if tile_type == 'empty':
        has_valid_locomotion = False
        if 'walking' in caps:
            if y + 1 < height and get_tile_type(grid[y + 1][x]) in ('solid', 'destructible'):
                has_valid_locomotion = True
        if 'ceiling climbing' in caps:
            if y - 1 >= 0 and get_tile_type(grid[y - 1][x]) in ('solid', 'destructible'):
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

def validate_level_solvability(grid, agents, locomotion_specs=None) -> bool:
    try:
        grid = parse_grid(grid)
        rows = len(grid)
        if rows == 0:
            return False
        cols = len(grid[0])
        if cols == 0:
            return False
        if not agents:
            return True
        locomotion_specs = locomotion_specs or {}
        for r in range(rows):
            if len(grid[r]) != cols:
                return False
        total_tiles = rows * cols
        destructible_count = 0
        for r in range(rows):
            for c in range(cols):
                t_type = get_tile_type(grid[r][c])
                if t_type == 'destructible':
                    destructible_count += 1
        destructible_density = destructible_count / total_tiles if total_tiles > 0 else 0.0
        parsed_agents = []
        for idx, agent in enumerate(agents):
            if isinstance(agent, dict):
                start_val = get_agent_value(agent, ('start', 'start_pos', 'start_coords'))
                goal_val = get_agent_value(agent, ('goal', 'goal_pos', 'goal_coords'))
                species = get_agent_value(agent, ('species', 'species_type', 'type', 'species_name'))
                capabilities = get_agent_value(agent, ('capabilities', 'capability_list'))
            elif isinstance(agent, (list, tuple)) and len(agent) >= 2:
                start_val = agent[0]
                goal_val = agent[1]
                species = agent[2] if len(agent) > 2 else None
                capabilities = None
            else:
                return False
            try:
                start = get_coords(start_val)
                goal = get_coords(goal_val)
            except Exception:
                return False
            if capabilities is None:
                if species and locomotion_specs:
                    if species in locomotion_specs:
                        capabilities = locomotion_specs[species]
                    else:
                        capabilities = []
                        species_lower = str(species).lower().strip()
                        for k, v in locomotion_specs.items():
                            if str(k).lower().strip() == species_lower:
                                capabilities = v
                                break
                else:
                    capabilities = []
            if capabilities is None:
                capabilities = []
            elif not isinstance(capabilities, (list, tuple, set)):
                capabilities = [capabilities]
            parsed_agents.append({'idx': idx, 'start': start, 'goal': goal, 'species': species, 'capabilities': list(capabilities), 'raw_agent': agent})
        max_nodes = 2000
        max_time = min(1000, max(200, rows * cols * 4))
        initial_paths = []
        empty_constraints = [{'vertex': set(), 'edge': set()} for _ in range(len(parsed_agents))]
        for idx, pa in enumerate(parsed_agents):
            path = low_level_astar(idx, pa['raw_agent'], grid, pa['capabilities'], destructible_density, pa['start'], pa['goal'], empty_constraints[idx], max_time)
            if path is None:
                return False
            initial_paths.append(path)
        cbs_heap = []
        node_id_counter = 0
        initial_cost = sum((len(p) - 1 for p in initial_paths))
        heapq.heappush(cbs_heap, (initial_cost, node_id_counter, initial_paths, empty_constraints))
        node_id_counter += 1
        nodes_expanded = 0
        while cbs_heap and nodes_expanded < max_nodes:
            cost, _, paths, constraints = heapq.heappop(cbs_heap)
            nodes_expanded += 1
            conflict = find_first_conflict(paths)
            if conflict is None:
                return True
            if conflict['type'] == 'vertex':
                i = conflict['agent_i']
                j = conflict['agent_j']
                cell = conflict['cell']
                t = conflict['time']
                new_constraints_i = copy_constraints(constraints)
                new_constraints_i[i]['vertex'].add((cell[0], cell[1], t))
                path_i = low_level_astar(i, parsed_agents[i]['raw_agent'], grid, parsed_agents[i]['capabilities'], destructible_density, parsed_agents[i]['start'], parsed_agents[i]['goal'], new_constraints_i[i], max_time)
                if path_i is not None:
                    new_paths = list(paths)
                    new_paths[i] = path_i
                    new_cost = sum((len(p) - 1 for p in new_paths))
                    heapq.heappush(cbs_heap, (new_cost, node_id_counter, new_paths, new_constraints_i))
                    node_id_counter += 1
                new_constraints_j = copy_constraints(constraints)
                new_constraints_j[j]['vertex'].add((cell[0], cell[1], t))
                path_j = low_level_astar(j, parsed_agents[j]['raw_agent'], grid, parsed_agents[j]['capabilities'], destructible_density, parsed_agents[j]['start'], parsed_agents[j]['goal'], new_constraints_j[j], max_time)
                if path_j is not None:
                    new_paths = list(paths)
                    new_paths[j] = path_j
                    new_cost = sum((len(p) - 1 for p in new_paths))
                    heapq.heappush(cbs_heap, (new_cost, node_id_counter, new_paths, new_constraints_j))
                    node_id_counter += 1
            elif conflict['type'] == 'edge':
                i = conflict['agent_i']
                j = conflict['agent_j']
                u = conflict['u']
                v = conflict['v']
                t = conflict['time']
                new_constraints_i = copy_constraints(constraints)
                new_constraints_i[i]['edge'].add((u[0], u[1], v[0], v[1], t))
                path_i = low_level_astar(i, parsed_agents[i]['raw_agent'], grid, parsed_agents[i]['capabilities'], destructible_density, parsed_agents[i]['start'], parsed_agents[i]['goal'], new_constraints_i[i], max_time)
                if path_i is not None:
                    new_paths = list(paths)
                    new_paths[i] = path_i
                    new_cost = sum((len(p) - 1 for p in new_paths))
                    heapq.heappush(cbs_heap, (new_cost, node_id_counter, new_paths, new_constraints_i))
                    node_id_counter += 1
                new_constraints_j = copy_constraints(constraints)
                new_constraints_j[j]['edge'].add((v[0], v[1], u[0], u[1], t))
                path_j = low_level_astar(j, parsed_agents[j]['raw_agent'], grid, parsed_agents[j]['capabilities'], destructible_density, parsed_agents[j]['start'], parsed_agents[j]['goal'], new_constraints_j[j], max_time)
                if path_j is not None:
                    new_paths = list(paths)
                    new_paths[j] = path_j
                    new_cost = sum((len(p) - 1 for p in new_paths))
                    heapq.heappush(cbs_heap, (new_cost, node_id_counter, new_paths, new_constraints_j))
                    node_id_counter += 1
        return False
    except Exception:
        return False

def has_capability(capability_list, cap_name):
    if not capability_list:
        return (False, None)
    cap_name_lower = cap_name.lower().replace('_', ' ').replace('-', ' ').strip()
    for cap in capability_list:
        if isinstance(cap, str):
            c_str = cap.lower().replace('_', ' ').replace('-', ' ').strip()
            if c_str == cap_name_lower:
                return (True, None)
            if cap_name_lower == 'ceiling climbing' and c_str in ('ceiling climbing', 'ceiling_climbing', 'ceiling', 'climbing'):
                return (True, None)
        elif isinstance(cap, (list, tuple)):
            if len(cap) > 0 and isinstance(cap[0], str):
                c_str = cap[0].lower().replace('_', ' ').replace('-', ' ').strip()
                if c_str == cap_name_lower:
                    val = cap[1] if len(cap) > 1 else None
                    return (True, val)
                if cap_name_lower == 'ceiling climbing' and c_str in ('ceiling climbing', 'ceiling_climbing', 'ceiling', 'climbing'):
                    val = cap[1] if len(cap) > 1 else None
                    return (True, val)
        elif isinstance(cap, dict):
            cap_lower = {str(k).lower(): v for k, v in cap.items()}
            c_type = cap_lower.get('type') or cap_lower.get('name') or cap_lower.get('capability')
            if isinstance(c_type, str):
                c_str = c_type.lower().replace('_', ' ').replace('-', ' ').strip()
                if c_str == cap_name_lower:
                    val = cap_lower.get('threshold') or cap_lower.get('value') or cap_lower.get('limit')
                    return (True, val)
                if cap_name_lower == 'ceiling climbing' and c_str in ('ceiling climbing', 'ceiling_climbing', 'ceiling', 'climbing'):
                    val = cap_lower.get('threshold') or cap_lower.get('value') or cap_lower.get('limit')
                    return (True, val)
    return (False, None)

def get_coords(val):
    if val is None:
        raise ValueError('Coordinate value is None')
    while isinstance(val, (list, tuple, set)) and len(val) == 1:
        val = next(iter(val))
    if isinstance(val, dict):
        lower_dict = {str(k).lower(): v for k, v in val.items()}
        r = None
        for k in ('r', 'row', 'y'):
            if k in lower_dict:
                r = lower_dict[k]
                break
        c = None
        for k in ('c', 'col', 'x'):
            if k in lower_dict:
                c = lower_dict[k]
                break
        if r is not None and c is not None:
            return (int(r), int(c))
        values = list(lower_dict.values())
        if len(values) >= 2:
            return (int(values[1]), int(values[0]))
        elif len(values) == 1:
            return (int(values[0]), 0)
        return (0, 0)
    if isinstance(val, (tuple, list, set)):
        lst = list(val)
        if len(lst) >= 2:
            return (int(lst[1]), int(lst[0]))
        elif len(lst) == 1:
            return (int(lst[0]), 0)
        return (0, 0)
    try:
        return (int(val), 0)
    except Exception:
        pass
    raise ValueError(f'Unknown coordinate format: {val}')

def get_agent_value(agent, field_names, default=None):
    if isinstance(agent, dict):
        lower_agent = {k.lower(): v for k, v in agent.items() if isinstance(k, str)}
        for name in field_names:
            name_lower = name.lower()
            if name_lower in lower_agent:
                return lower_agent[name_lower]
            if name in agent:
                return agent[name]
    else:
        for name in field_names:
            if hasattr(agent, name):
                return getattr(agent, name)
            for attr in (name.lower(), name.capitalize(), name.upper()):
                if hasattr(agent, attr):
                    return getattr(agent, attr)
    return default

def is_passable(r, c, grid, capabilities, destructible_density, agent, start_coords, goal_coords):
    rows = len(grid)
    cols = len(grid[0]) if rows > 0 else 0
    if not (0 <= r < rows and 0 <= c < cols):
        return False
    tile_type = get_tile_type(grid[r][c])
    if tile_type == 'solid':
        return False
    if tile_type == 'destructible':
        has_burrow, threshold = has_capability(capabilities, 'burrowing')
        if not has_burrow:
            return False
        if threshold is None:
            threshold = get_agent_value(agent, ('burrow_threshold', 'threshold', 'burrowing_threshold'))
        if threshold is None:
            threshold = 0.5
        try:
            threshold = float(threshold)
        except ValueError:
            threshold = 0.5
        return destructible_density <= threshold
    if tile_type == 'liquid':
        has_swim, _ = has_capability(capabilities, 'swimming')
        return has_swim
    if tile_type == 'empty':
        has_fly, _ = has_capability(capabilities, 'flying')
        if has_fly:
            return True
        has_walk, _ = has_capability(capabilities, 'walking')
        has_climb, _ = has_capability(capabilities, 'ceiling_climbing')
        if has_walk:
            if r + 1 < rows:
                below_type = get_tile_type(grid[r + 1][c])
                if below_type in ('solid', 'destructible'):
                    return True
        if has_climb:
            if r - 1 >= 0:
                above_type = get_tile_type(grid[r - 1][c])
                if above_type in ('solid', 'destructible'):
                    return True
        return False
    return False

def low_level_astar(agent_idx, agent, grid, capabilities, destructible_density, start, goal, constraints, max_time):
    if not is_passable(start[0], start[1], grid, capabilities, destructible_density, agent, start, goal):
        return None
    if not is_passable(goal[0], goal[1], grid, capabilities, destructible_density, agent, start, goal):
        return None
    vertex_cons = constraints.get('vertex', set())
    edge_cons = constraints.get('edge', set())
    if (start[0], start[1], 0) in vertex_cons:
        return None
    heap = []
    counter = 0
    h = abs(start[0] - goal[0]) + abs(start[1] - goal[1])
    heapq.heappush(heap, (h, 0, counter, start[0], start[1], (start,)))
    counter += 1
    visited = set()
    rows = len(grid)
    cols = len(grid[0])
    while heap:
        f, t, _, r, c, path = heapq.heappop(heap)
        state_ident = (r, c, t)
        if state_ident in visited:
            continue
        visited.add(state_ident)
        if (r, c) == goal:
            can_stay = True
            for cr, cc, ct in vertex_cons:
                if (cr, cc) == goal and ct >= t:
                    can_stay = False
                    break
            if can_stay:
                return list(path)
        if t >= max_time:
            continue
        moves = [(0, 1), (0, -1), (1, 0), (-1, 0), (0, 0)]
        for dr, dc in moves:
            nr, nc = (r + dr, c + dc)
            if not is_passable(nr, nc, grid, capabilities, destructible_density, agent, start, goal):
                continue
            if (nr, nc, t + 1) in vertex_cons:
                continue
            if (r, c, nr, nc, t) in edge_cons:
                continue
            next_state_ident = (nr, nc, t + 1)
            if next_state_ident in visited:
                continue
            next_g = t + 1
            next_h = abs(nr - goal[0]) + abs(nc - goal[1])
            next_f = next_g + next_h
            heapq.heappush(heap, (next_f, next_g, counter, nr, nc, path + ((nr, nc),)))
            counter += 1
    return None

def find_first_conflict(paths):
    num_agents = len(paths)
    max_len = max((len(p) for p in paths))
    for t in range(max_len + num_agents + 2):
        positions = []
        for i in range(num_agents):
            p = paths[i]
            pos = p[t] if t < len(p) else p[-1]
            positions.append(pos)
        for i in range(num_agents):
            for j in range(i + 1, num_agents):
                if positions[i] == positions[j]:
                    return {'type': 'vertex', 'agent_i': i, 'agent_j': j, 'cell': positions[i], 'time': t}
        next_positions = []
        for i in range(num_agents):
            p = paths[i]
            pos = p[t + 1] if t + 1 < len(p) else p[-1]
            next_positions.append(pos)
        for i in range(num_agents):
            for j in range(i + 1, num_agents):
                u_i, v_i = (positions[i], next_positions[i])
                u_j, v_j = (positions[j], next_positions[j])
                if u_i == v_j and v_i == u_j and (u_i != v_i):
                    return {'type': 'edge', 'agent_i': i, 'agent_j': j, 'u': u_i, 'v': v_i, 'time': t}
    return None

def copy_constraints(constraints):
    new_cons = []
    for c in constraints:
        new_cons.append({'vertex': set(c['vertex']), 'edge': set(c['edge'])})
    return new_cons
from typing import Union