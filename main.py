#!/usr/bin/env python
import sys
import os
import math
import pygame

# Insert repo root and src paths to ensure Drizzlet modules can be imported
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from drizzlet.math.quaternion import Quaternion
from drizzlet.math.viscoelastic import caputo_fractional_derivative, kelvin_voigt_stress
from drizzlet.math.prng import murmurhash3_32, Xoshiro128StarStar
from drizzlet.physics.rigidbody import VerletParticle, VerletSolver
from drizzlet.physics.qp_solver import QPCBFSolver
from drizzlet.physics.active_ragdoll import ActiveRagdollJoint, MuscleFatigueSystem
from drizzlet.physiology.morphology import Segment, Joint, SkeletonDAG, LimbFactory
from drizzlet.world.validation import validate_level_solvability, get_tile_type

# Simple local low-level A* pathfinder mirroring validation.py passable rules
# to draw visual paths for Crawler and Swimmer.
def is_tile_passable(r, c, grid, capabilities):
    rows = len(grid)
    cols = len(grid[0]) if rows > 0 else 0
    if not (0 <= r < rows and 0 <= c < cols):
        return False
    tile = grid[r][c]
    tile_type = get_tile_type(tile)
    if tile_type == 'solid':
        return False
    if tile_type == 'destructible':
        return 'burrowing' in capabilities
    if tile_type == 'liquid':
        return 'swimming' in capabilities
    if tile_type == 'empty':
        if 'flying' in capabilities:
            return True
        if 'walking' in capabilities:
            if r + 1 < rows:
                below = get_tile_type(grid[r + 1][c])
                if below in ('solid', 'destructible'):
                    return True
        if 'ceiling_climbing' in capabilities:
            if r - 1 >= 0:
                above = get_tile_type(grid[r - 1][c])
                if above in ('solid', 'destructible'):
                    return True
        return False
    return False

def find_visual_path(grid, start, goal, capabilities):
    import heapq
    rows = len(grid)
    cols = len(grid[0])
    if not is_tile_passable(start[0], start[1], grid, capabilities):
        return None
    if not is_tile_passable(goal[0], goal[1], grid, capabilities):
        return None
    heap = []
    # (f_score, g_score, r, c, path)
    heapq.heappush(heap, (abs(start[0] - goal[0]) + abs(start[1] - goal[1]), 0, start[0], start[1], [start]))
    visited = set()
    while heap:
        f, g, r, c, path = heapq.heappop(heap)
        if (r, c) == goal:
            return path
        if (r, c) in visited:
            continue
        visited.add((r, c))
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols:
                if is_tile_passable(nr, nc, grid, capabilities):
                    heapq.heappush(heap, (g + 1 + abs(nr - goal[0]) + abs(nc - goal[1]), g + 1, nr, nc, path + [(nr, nc)]))
    return None

def main():
    pygame.init()
    SCREEN_WIDTH, SCREEN_HEIGHT = 800, 600
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Drizzlet Wave 0 Interactive Sandbox")
    clock = pygame.time.Clock()
    
    # Fonts
    try:
        font_title = pygame.font.SysFont("outfit", 24, bold=True)
        font_tab = pygame.font.SysFont("outfit", 16, bold=True)
        font_ui = pygame.font.SysFont("outfit", 14)
        font_status = pygame.font.SysFont("outfit", 18, bold=True)
    except Exception:
        font_title = pygame.font.Font(None, 28)
        font_tab = pygame.font.Font(None, 18)
        font_ui = pygame.font.Font(None, 14)
        font_status = pygame.font.Font(None, 20)

    # Color Palette
    BG_COLOR = (18, 18, 24)       # Deep slate charcoal
    CARD_BG = (28, 28, 38)        # Slightly lighter slate
    TEXT_COLOR = (240, 240, 245)
    TAB_ACTIVE_COLOR = (0, 180, 255)
    TAB_INACTIVE_COLOR = (100, 110, 130)
    BORDER_COLOR = (50, 50, 70)
    BUTTON_HOVER = (40, 45, 60)
    
    # Tabs: 0 = World Solver, 1 = Genome Morphology, 2 = Active Ragdoll
    active_tab = 0
    tabs_rects = [
        pygame.Rect(50, 60, 220, 40),
        pygame.Rect(290, 60, 220, 40),
        pygame.Rect(530, 60, 220, 40)
    ]
    tabs_labels = [
        "1. Procedural Solver",
        "2. Genome Morphology",
        "3. Active Ragdoll"
    ]

    # --- TAB 0 STATE (Procedural Solver) ---
    grid_rows, grid_cols = 16, 16
    grid = [[0 for _ in range(grid_cols)] for _ in range(grid_rows)]
    # Setup some starting obstacle features
    for col in range(grid_cols):
        grid[8][col] = 1 # Solid floor partition in middle
    grid[8][4] = 0 # Opening in solid floor
    grid[8][11] = 0
    for row in range(4, 8):
        grid[row][8] = 2 # Water block pool
    grid[12][6] = 3 # Destructible clay block
    grid[12][7] = 3
    grid[12][8] = 3

    # Agents
    # Red Agent: Crawler (needs Ground or Ceiling connection)
    crawler_agent = {
        'start_coords': (1, 1),
        'goal_coords': (14, 14),
        'species': 'Crawler',
        'capabilities': ['walking', 'ceiling_climbing']
    }
    # Green Agent: Swimmer (can only pass through water/liquid)
    swimmer_agent = {
        'start_coords': (5, 8),
        'goal_coords': (14, 8),
        'species': 'Swimmer',
        'capabilities': ['swimming']
    }

    # --- TAB 1 STATE (Genome Morphology) ---
    genome_n = 5
    genome_has_tail = True
    genome_limb_segments = 3
    genome_radial = False
    genome_dirty = True
    skeleton_dag = None

    # --- TAB 2 STATE (Active Ragdoll Physics) ---
    # Verlet chain of particles
    particles = []
    rest_len = 45.0
    for i in range(6):
        particles.append(
            VerletParticle(
                position=[400.0, 150.0 + i * rest_len],
                previous_position=[400.0, 150.0 + i * rest_len],
                acceleration=[0.0, 0.0],
                mass=1.0 if i > 0 else 0.0, # Make head immovable/mouse-anchored
                radius=15.0 - i * 1.5
            )
        )
    solver = VerletSolver(boundaries=[('plane', [0.0, -1.0], [0.0, 520.0])], gravity=[0.0, 200.0])
    
    # Active Ragdoll Joints
    joints = []
    for i in range(5):
        joints.append(ActiveRagdollJoint(current_angle=0.0, target_angle=0.0, angular_velocity=0.0, torque_limit=8.0, Kp_max=150.0, Kd=2.0))
    fatigue_system = MuscleFatigueSystem(stamina=1.0, recovery_tau=6.0, fatigue_gamma=0.08)
    
    prev_joint_angles = [0.0] * 5
    drag_head = False

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        mouse_pos = pygame.mouse.get_pos()
        mouse_pressed = pygame.mouse.get_pressed()

        # Handle events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                # Tab switches
                for idx, r in enumerate(tabs_rects):
                    if r.collidepoint(event.pos):
                        active_tab = idx
                
                # Tab 0: Level editing grid click
                if active_tab == 0:
                    grid_offset_x = 100
                    grid_offset_y = 130
                    tile_size = 28
                    gx = (event.pos[0] - grid_offset_x) // tile_size
                    gy = (event.pos[1] - grid_offset_y) // tile_size
                    if 0 <= gx < grid_cols and 0 <= gy < grid_rows:
                        # Cycles: Empty -> Solid -> Liquid -> Destructible -> Empty
                        grid[gy][gx] = (grid[gy][gx] + 1) % 4

                # Tab 1: GUI buttons for genome morphology
                if active_tab == 1:
                    # Spine N + / -
                    if pygame.Rect(120, 210, 30, 25).collidepoint(event.pos) and genome_n < 10:
                        genome_n += 1
                        genome_dirty = True
                    elif pygame.Rect(80, 210, 30, 25).collidepoint(event.pos) and genome_n > 1:
                        genome_n -= 1
                        genome_dirty = True
                    # Has Tail Toggle
                    elif pygame.Rect(80, 280, 100, 25).collidepoint(event.pos):
                        genome_has_tail = not genome_has_tail
                        genome_dirty = True
                    # Limb Segment + / -
                    elif pygame.Rect(120, 350, 30, 25).collidepoint(event.pos) and genome_limb_segments < 5:
                        genome_limb_segments += 1
                        genome_dirty = True
                    elif pygame.Rect(80, 350, 30, 25).collidepoint(event.pos) and genome_limb_segments > 1:
                        genome_limb_segments -= 1
                        genome_dirty = True
                    # Symmetry mode toggle
                    elif pygame.Rect(80, 420, 100, 25).collidepoint(event.pos):
                        genome_radial = not genome_radial
                        genome_dirty = True

        # Render background
        screen.fill(BG_COLOR)

        # Header Title
        title_surf = font_title.render("DRIZZLET — Wave 0 Foundations Sandbox", True, TEXT_COLOR)
        screen.blit(title_surf, (50, 20))

        # Render Tabs navigation bar
        for idx, rect in enumerate(tabs_rects):
            is_active = (active_tab == idx)
            is_hovered = rect.collidepoint(mouse_pos)
            
            # Tab base card
            pygame.draw.rect(screen, CARD_BG if is_active or is_hovered else BG_COLOR, rect, border_radius=6)
            pygame.draw.rect(screen, BORDER_COLOR if not is_active else TAB_ACTIVE_COLOR, rect, width=1 if not is_active else 2, border_radius=6)
            
            # Tab label
            label_color = TEXT_COLOR if is_active or is_hovered else TAB_INACTIVE_COLOR
            label_surf = font_tab.render(tabs_labels[idx], True, label_color)
            label_rect = label_surf.get_rect(center=rect.center)
            screen.blit(label_surf, label_rect)
            
            # Active glowing underline
            if is_active:
                pygame.draw.line(screen, TAB_ACTIVE_COLOR, (rect.left + 20, rect.bottom - 4), (rect.right - 20, rect.bottom - 4), 3)

        # ==========================================
        # TAB 0: PROCEDURAL SOLVER
        # ==========================================
        if active_tab == 0:
            grid_offset_x = 100
            grid_offset_y = 130
            tile_size = 28

            # Renders grid board
            for r in range(grid_rows):
                for c in range(grid_cols):
                    tile_val = grid[r][c]
                    tile_rect = pygame.Rect(grid_offset_x + c * tile_size, grid_offset_y + r * tile_size, tile_size - 1, tile_size - 1)
                    
                    if tile_val == 1:   # Solid
                        color = (45, 45, 55)
                    elif tile_val == 2: # Liquid
                        color = (0, 120, 255)
                    elif tile_val == 3: # Destructible
                        color = (130, 80, 50)
                    else:               # Empty
                        color = (25, 25, 30)
                        
                    pygame.draw.rect(screen, color, tile_rect, border_radius=3)
                    pygame.draw.rect(screen, BORDER_COLOR, tile_rect, width=1, border_radius=3)

            # Draw start/goal locations
            c_start = crawler_agent['start_coords']
            c_goal = crawler_agent['goal_coords']
            s_start = swimmer_agent['start_coords']
            s_goal = swimmer_agent['goal_coords']
            
            # Draw Crawler markers (Red)
            pygame.draw.rect(screen, (255, 60, 60), (grid_offset_x + c_start[1] * tile_size + 4, grid_offset_y + c_start[0] * tile_size + 4, tile_size - 9, tile_size - 9), border_radius=4)
            pygame.draw.circle(screen, (255, 60, 60), (grid_offset_x + c_goal[1] * tile_size + 14, grid_offset_y + c_goal[0] * tile_size + 14), 7)
            # Label
            screen.blit(font_ui.render("S1", True, (255, 255, 255)), (grid_offset_x + c_start[1] * tile_size + 8, grid_offset_y + c_start[0] * tile_size + 6))
            screen.blit(font_ui.render("G1", True, (255, 255, 255)), (grid_offset_x + c_goal[1] * tile_size + 8, grid_offset_y + c_goal[0] * tile_size + 6))

            # Draw Swimmer markers (Green)
            pygame.draw.rect(screen, (60, 255, 60), (grid_offset_x + s_start[1] * tile_size + 4, grid_offset_y + s_start[0] * tile_size + 4, tile_size - 9, tile_size - 9), border_radius=4)
            pygame.draw.circle(screen, (60, 255, 60), (grid_offset_x + s_goal[1] * tile_size + 14, grid_offset_y + s_goal[0] * tile_size + 14), 7)
            screen.blit(font_ui.render("S2", True, (0, 0, 0)), (grid_offset_x + s_start[1] * tile_size + 8, grid_offset_y + s_start[0] * tile_size + 6))
            screen.blit(font_ui.render("G2", True, (0, 0, 0)), (grid_offset_x + s_goal[1] * tile_size + 8, grid_offset_y + s_goal[0] * tile_size + 6))

            # Solve multi-agent path solvability via Drizzlet validate_level_solvability CBS solver!
            # Locomotion spec configurations
            locomotion_specs = {
                'Crawler': ['walking', 'ceiling_climbing'],
                'Swimmer': ['swimming']
            }
            agents = [
                {'start': [c_start[0], c_start[1]], 'goal': [c_goal[0], c_goal[1]], 'species': 'Crawler'},
                {'start': [s_start[0], s_start[1]], 'goal': [s_goal[0], s_goal[1]], 'species': 'Swimmer'}
            ]
            solvable = validate_level_solvability(grid, agents, locomotion_specs)

            # Draw solver paths if solvable
            if solvable:
                c_path = find_visual_path(grid, c_start, c_goal, ['walking', 'ceiling_climbing'])
                s_path = find_visual_path(grid, s_start, s_goal, ['swimming'])
                
                # Draw crawler path (dotted red line)
                if c_path:
                    for i in range(len(c_path) - 1):
                        p1 = (grid_offset_x + c_path[i][1] * tile_size + 14, grid_offset_y + c_path[i][0] * tile_size + 14)
                        p2 = (grid_offset_x + c_path[i+1][1] * tile_size + 14, grid_offset_y + c_path[i+1][0] * tile_size + 14)
                        pygame.draw.line(screen, (255, 60, 60), p1, p2, 3)
                        
                # Draw swimmer path (dotted green line)
                if s_path:
                    for i in range(len(s_path) - 1):
                        p1 = (grid_offset_x + s_path[i][1] * tile_size + 14, grid_offset_y + s_path[i][0] * tile_size + 14)
                        p2 = (grid_offset_x + s_path[i+1][1] * tile_size + 14, grid_offset_y + s_path[i+1][0] * tile_size + 14)
                        pygame.draw.line(screen, (60, 255, 60), p1, p2, 3)

            # Render Status Dashboard
            dash_rect = pygame.Rect(570, 130, 180, 420)
            pygame.draw.rect(screen, CARD_BG, dash_rect, border_radius=8)
            pygame.draw.rect(screen, BORDER_COLOR, dash_rect, width=1, border_radius=8)
            
            # Status badge
            status_text = "MAP SOLVABLE" if solvable else "MAP UNSOLVABLE"
            status_color = (60, 255, 120) if solvable else (255, 80, 80)
            status_surf = font_status.render(status_text, True, status_color)
            screen.blit(status_surf, (dash_rect.x + 15, dash_rect.y + 20))
            
            # Instructions
            desc_y = dash_rect.y + 70
            instructions = [
                "Left-click cells on the",
                "left grid to toggle:",
                " • Dark = Empty",
                " • Grey = Solid",
                " • Blue = Liquid",
                " • Brown = Clay",
                "",
                "Agents:",
                " • Crawler (S1->G1):",
                "   Uses Ground / Ceiling",
                " • Swimmer (S2->G2):",
                "   Uses Liquid tiles",
                "",
                "Dynamic CBS solvers",
                "running in background."
            ]
            for inst in instructions:
                screen.blit(font_ui.render(inst, True, TEXT_COLOR), (dash_rect.x + 15, desc_y))
                desc_y += 18

        # ==========================================
        # TAB 1: GENOME MORPHOLOGY
        # ==========================================
        elif active_tab == 1:
            # Control sidebar
            ctrl_rect = pygame.Rect(50, 130, 220, 420)
            pygame.draw.rect(screen, CARD_BG, ctrl_rect, border_radius=8)
            pygame.draw.rect(screen, BORDER_COLOR, ctrl_rect, width=1, border_radius=8)
            
            # N segments
            screen.blit(font_status.render("Spine Segments", True, TEXT_COLOR), (ctrl_rect.x + 20, ctrl_rect.y + 20))
            # Minus button
            pygame.draw.rect(screen, BUTTON_HOVER, (80, 210, 30, 25), border_radius=4)
            screen.blit(font_status.render("-", True, TEXT_COLOR), (90, 212))
            # N value
            screen.blit(font_status.render(str(genome_n), True, TAB_ACTIVE_COLOR), (160, 212))
            # Plus button
            pygame.draw.rect(screen, BUTTON_HOVER, (120, 210, 30, 25), border_radius=4)
            screen.blit(font_status.render("+", True, TEXT_COLOR), (130, 212))

            # Tail toggle
            screen.blit(font_status.render("Appendage Tail", True, TEXT_COLOR), (ctrl_rect.x + 20, ctrl_rect.y + 90))
            tail_btn_color = (0, 150, 255) if genome_has_tail else BUTTON_HOVER
            pygame.draw.rect(screen, tail_btn_color, (80, 280, 100, 25), border_radius=4)
            tail_lbl = "ENABLED" if genome_has_tail else "DISABLED"
            screen.blit(font_ui.render(tail_lbl, True, TEXT_COLOR), (105, 285))

            # Limb segments count
            screen.blit(font_status.render("Limb Segments", True, TEXT_COLOR), (ctrl_rect.x + 20, ctrl_rect.y + 160))
            # Minus button
            pygame.draw.rect(screen, BUTTON_HOVER, (80, 350, 30, 25), border_radius=4)
            screen.blit(font_status.render("-", True, TEXT_COLOR), (90, 352))
            # Value
            screen.blit(font_status.render(str(genome_limb_segments), True, TAB_ACTIVE_COLOR), (160, 352))
            # Plus button
            pygame.draw.rect(screen, BUTTON_HOVER, (120, 350, 30, 25), border_radius=4)
            screen.blit(font_status.render("+", True, TEXT_COLOR), (130, 352))

            # Symmetry mode toggle
            screen.blit(font_status.render("Symmetry Mode", True, TEXT_COLOR), (ctrl_rect.x + 20, ctrl_rect.y + 230))
            sym_color = (0, 150, 255) if genome_radial else BUTTON_HOVER
            pygame.draw.rect(screen, sym_color, (80, 420, 100, 25), border_radius=4)
            sym_lbl = "RADIAL (x4)" if genome_radial else "BILATERAL"
            screen.blit(font_ui.render(sym_lbl, True, TEXT_COLOR), (95, 425))

            # Generate/rebuild skeleton if state is dirty
            if genome_dirty or skeleton_dag is None:
                # Assemble genome dict
                genome_dict = {
                    'N': genome_n,
                    'width': 0.8,
                    'height': 0.8,
                    'length': 1.0,
                    'mass': 1.5,
                    'has_tail': genome_has_tail,
                    'limb_profiles': [1, 3],
                    'limb_segment_count': genome_limb_segments,
                    'limb_width': 0.4,
                    'limb_height': 0.4,
                    'limb_length': 0.6,
                    'limb_mass': 0.3,
                    'symmetry_mode': {1: 'radial' if genome_radial else 'bilateral', 3: 'radial' if genome_radial else 'bilateral'},
                    'radial_count': {1: 4, 3: 4},
                    'functional_types': {1: 'stance', 3: 'sensory'},
                    'joint_type': 'spherical'
                }
                skeleton_dag = SkeletonDAG.assemble_spine(genome_dict)
                skeleton_dag.attach_limbs(genome_dict)
                genome_dirty = False

            # Draw morphology skeleton DAG in the right view panel
            view_rect = pygame.Rect(290, 130, 460, 420)
            pygame.draw.rect(screen, CARD_BG, view_rect, border_radius=8)
            pygame.draw.rect(screen, BORDER_COLOR, view_rect, width=1, border_radius=8)
            
            # Draw coordinate axes indicators
            screen.blit(font_ui.render("CREATURE SKELETAL DAG VIEW (Isometric Projection)", True, TAB_INACTIVE_COLOR), (view_rect.x + 20, view_rect.y + 15))
            screen.blit(font_ui.render("Segment functional colors: Head (Gold), Spine (Grey), Tail (Purple), Limbs (Mint)", True, TAB_INACTIVE_COLOR), (view_rect.x + 20, view_rect.y + 35))

            # Coordinate projection parameters
            center_x = view_rect.x + 120
            center_y = view_rect.y + 210
            scale_factor = 45.0

            def project_coords(x, y, z):
                # 3D -> 2D projection
                # Rotate slightly in 3D space to give depth perspective
                angle_y = math.radians(35)
                angle_x = math.radians(15)
                # Rotate around Y
                rx = x * math.cos(angle_y) - z * math.sin(angle_y)
                rz = x * math.sin(angle_y) + z * math.cos(angle_y)
                # Rotate around X
                ry = y * math.cos(angle_x) - rz * math.sin(angle_x)
                
                screen_x = int(center_x + rx * scale_factor)
                screen_y = int(center_y + ry * scale_factor)
                return (screen_x, screen_y)

            # Draw DAG links (joints)
            for name, seg in skeleton_dag.segments.items():
                if seg.parent is not None:
                    p1 = project_coords(*seg.parent.position)
                    p2 = project_coords(*seg.position)
                    pygame.draw.line(screen, BORDER_COLOR, p1, p2, 4)

            # Draw DAG nodes (segments)
            for name, seg in skeleton_dag.segments.items():
                p = project_coords(*seg.position)
                
                # Determine colors based on segments functional type/name
                if name == 'Head':
                    node_color = (255, 195, 0) # Gold
                    radius = 12
                elif name.startswith('Spine_'):
                    node_color = (120, 125, 135) # Grey
                    radius = 9
                elif name == 'Tail' or name == 'Abdomen':
                    node_color = (175, 75, 225) # Purple
                    radius = 9
                elif 'Limb_' in name:
                    node_color = (60, 230, 160) # Mint
                    radius = 6
                else:
                    node_color = (255, 255, 255)
                    radius = 8
                    
                pygame.draw.circle(screen, node_color, p, radius)
                pygame.draw.circle(screen, (0, 0, 0), p, radius, width=2)

            # Draw segment count & details on right sidebar of view
            details_x = view_rect.right - 140
            details_y = view_rect.y + 60
            screen.blit(font_ui.render(f"DAG Segments: {len(skeleton_dag.segments)}", True, TEXT_COLOR), (details_x, details_y))
            screen.blit(font_ui.render(f"DAG Joints: {len(skeleton_dag.joints)}", True, TEXT_COLOR), (details_x, details_y + 20))
            
            # Print physical properties of some segments
            if 'Head' in skeleton_dag.segments:
                h_seg = skeleton_dag.segments['Head']
                screen.blit(font_ui.render("Head properties:", True, TAB_INACTIVE_COLOR), (details_x, details_y + 60))
                screen.blit(font_ui.render(f"Mass: {h_seg.mass:.2f} kg", True, TEXT_COLOR), (details_x, details_y + 80))
                screen.blit(font_ui.render(f"W: {h_seg.w:.2f}", True, TEXT_COLOR), (details_x, details_y + 100))
                screen.blit(font_ui.render(f"H: {h_seg.h:.2f}", True, TEXT_COLOR), (details_x, details_y + 120))
                screen.blit(font_ui.render(f"L: {h_seg.l:.2f}", True, TEXT_COLOR), (details_x, details_y + 140))
                
                # Principal moment of inertia tensor diagonal elements
                screen.blit(font_ui.render("Inertia Diag:", True, TAB_INACTIVE_COLOR), (details_x, details_y + 180))
                screen.blit(font_ui.render(f"Ixx: {h_seg.I_diag[0]:.2f}", True, TEXT_COLOR), (details_x, details_y + 200))
                screen.blit(font_ui.render(f"Iyy: {h_seg.I_diag[1]:.2f}", True, TEXT_COLOR), (details_x, details_y + 220))
                screen.blit(font_ui.render(f"Izz: {h_seg.I_diag[2]:.2f}", True, TEXT_COLOR), (details_x, details_y + 240))

        # ==========================================
        # TAB 2: ACTIVE RAGDOLL PHYSICS
        # ==========================================
        elif active_tab == 2:
            # Render physics panels
            # Left panel info
            info_rect = pygame.Rect(50, 130, 220, 420)
            pygame.draw.rect(screen, CARD_BG, info_rect, border_radius=8)
            pygame.draw.rect(screen, BORDER_COLOR, info_rect, width=1, border_radius=8)
            
            screen.blit(font_status.render("Active Ragdoll", True, TEXT_COLOR), (info_rect.x + 20, info_rect.y + 20))
            screen.blit(font_status.render("Fatigue Control", True, TEXT_COLOR), (info_rect.x + 20, info_rect.y + 40))
            
            desc_lines = [
                "Verlet Integration chain",
                "simulating a muscular spine.",
                "",
                "Dragging the Head",
                "causes muscles to flex,",
                "draining stamina/strength.",
                "",
                "Floor barrier is active",
                "at the bottom boundary.",
                "",
                "Controls:",
                " • Left-click and DRAG",
                "   the glowing Head node",
                "   to pull the ragdoll."
            ]
            desc_y = info_rect.y + 90
            for line in desc_lines:
                screen.blit(font_ui.render(line, True, TEXT_COLOR), (info_rect.x + 20, desc_y))
                desc_y += 18

            # Right Panel Area
            sim_rect = pygame.Rect(290, 130, 460, 420)
            pygame.draw.rect(screen, CARD_BG, sim_rect, border_radius=8)
            pygame.draw.rect(screen, BORDER_COLOR, sim_rect, width=1, border_radius=8)
            
            # Draw floor
            pygame.draw.line(screen, (255, 100, 0), (sim_rect.left, 520), (sim_rect.right, 520), 4)
            screen.blit(font_ui.render("RIGID FLOOR BARRIER", True, (255, 100, 0)), (sim_rect.left + 20, 525))

            # Dragging logic
            head_p = particles[0]
            head_proj_x = head_p.position[0]
            head_proj_y = head_p.position[1]
            dist_to_mouse = math.sqrt((mouse_pos[0] - head_proj_x) ** 2 + (mouse_pos[1] - head_proj_y) ** 2)
            
            if mouse_pressed[0]:
                if not drag_head and dist_to_mouse < 30.0:
                    drag_head = True
                if drag_head:
                    # Constrain to sim_rect
                    target_x = max(sim_rect.left + 20, min(sim_rect.right - 20, mouse_pos[0]))
                    target_y = max(sim_rect.top + 20, min(500.0, mouse_pos[1]))
                    head_p.position = [target_x, target_y]
                    head_p.previous_position = [target_x, target_y]
            else:
                drag_head = False

            # Active joints: Calculate Segment Angles and apply muscular restoring forces
            # Segment i connects particle i to i+1
            segment_angles = []
            for i in range(5):
                p_start = particles[i]
                p_end = particles[i+1]
                dx = p_end.position[0] - p_start.position[0]
                dy = p_end.position[1] - p_start.position[1]
                angle = math.atan2(dy, dx)
                segment_angles.append(angle)

            # Compute angular velocity and apply active torque
            for i in range(5):
                angle = segment_angles[i]
                # Joint angle relative to vertical (or preceding joint)
                current_angle = angle - math.pi / 2 # Rest angle is straight down (pi/2 radians)
                target_angle = 0.0
                
                # Compute angular velocity
                dt_val = dt if dt > 0.0 else 0.016
                omega = (current_angle - prev_joint_angles[i]) / dt_val
                prev_joint_angles[i] = current_angle
                
                # Configure joint state
                joints[i].current_angle = current_angle
                joints[i].target_angle = target_angle
                joints[i].angular_velocity = omega

            # Update Muscle Fatigue stamina and scale down joint torque gains dynamically
            fatigue_system.tick(joints, dt, damage_factor=0.0)

            # Apply active joint torque as perpendicular restoring force to push Verlet particles
            for i in range(5):
                p_start = particles[i]
                p_end = particles[i+1]
                dx = p_end.position[0] - p_start.position[0]
                dy = p_end.position[1] - p_start.position[1]
                L = math.sqrt(dx**2 + dy**2)
                if L > 0.0:
                    # Perpendicular unit vector normal
                    perp_x = -dy / L
                    perp_y = dx / L
                    
                    # Force scale = torque / length
                    torque = joints[i].torque
                    force_scale = torque / L
                    
                    # Add to particle accelerations
                    p_end.acceleration[0] += perp_x * force_scale / p_end.mass
                    p_end.acceleration[1] += perp_y * force_scale / p_end.mass
                    
                    if p_start.mass > 0.0:
                        p_start.acceleration[0] -= perp_x * force_scale / p_start.mass
                        p_start.acceleration[1] -= perp_y * force_scale / p_start.mass

            # Run Verlet Particle Solver physics integration!
            solver.integrate(particles, dt, substeps=4)

            # Reset particle accelerations
            for p in particles:
                p.acceleration = [0.0, 0.0]

            # Enforce rigid distance segment constraints
            for _ in range(8): # Distance constraint relaxation iterations
                for i in range(5):
                    p1 = particles[i]
                    p2 = particles[i+1]
                    dx = p2.position[0] - p1.position[0]
                    dy = p2.position[1] - p1.position[1]
                    dist = math.sqrt(dx**2 + dy**2)
                    diff = rest_len - dist
                    offset_x = (dx / dist) * diff * 0.5
                    offset_y = (dy / dist) * diff * 0.5
                    
                    if p1.mass > 0.0:
                        p1.position[0] -= offset_x
                        p1.position[1] -= offset_y
                    if p2.mass > 0.0:
                        p2.position[0] += offset_x
                        p2.position[1] += offset_y

            # Draw Ragdoll links
            for i in range(5):
                p1 = (int(particles[i].position[0]), int(particles[i].position[1]))
                p2 = (int(particles[i+1].position[0]), int(particles[i+1].position[1]))
                pygame.draw.line(screen, (80, 100, 140), p1, p2, 6)

            # Draw Ragdoll nodes
            for idx, p in enumerate(particles):
                pos = (int(p.position[0]), int(p.position[1]))
                # Fade color from Green to Red based on stamina
                # Stamina color gradient
                glow_color = (
                    int(255 * (1.0 - fatigue_system.stamina)),
                    int(255 * fatigue_system.stamina),
                    int(50 + 200 * (1.0 - fatigue_system.stamina))
                )
                if idx == 0: # Head is golden/greenish
                    pygame.draw.circle(screen, (255, 215, 0), pos, int(p.radius))
                    pygame.draw.circle(screen, glow_color, pos, int(p.radius), width=3)
                else:
                    pygame.draw.circle(screen, glow_color, pos, int(p.radius))
                    pygame.draw.circle(screen, TEXT_COLOR, pos, int(p.radius), width=1)

            # Draw Stamina Bar HUD
            stamina_rect = pygame.Rect(sim_rect.x + 30, sim_rect.y + 30, 400, 25)
            pygame.draw.rect(screen, (40, 40, 50), stamina_rect, border_radius=4)
            
            fill_width = int(stamina_rect.width * fatigue_system.stamina)
            fill_rect = pygame.Rect(stamina_rect.x, stamina_rect.y, fill_width, stamina_rect.height)
            
            # Stamina color gradient matching fatigue state
            stamina_color = (
                int(255 * (1.0 - fatigue_system.stamina)),
                int(255 * fatigue_system.stamina),
                60
            )
            pygame.draw.rect(screen, stamina_color, fill_rect, border_radius=4)
            pygame.draw.rect(screen, BORDER_COLOR, stamina_rect, width=1, border_radius=4)
            
            stamina_txt = f"MUSCLE STAMINA: {int(fatigue_system.stamina * 100)}%"
            screen.blit(font_ui.render(stamina_txt, True, TEXT_COLOR), (stamina_rect.x + 10, stamina_rect.y + 5))

        # Update display
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
