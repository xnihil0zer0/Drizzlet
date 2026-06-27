# Drizzlet: Player Species, Locomotion, and Procedural Level Generation Rules
**Sub-Design Document v1.0.0**

This document details the mechanics, physics equations, data structures, and procedural generation constraints governing player movement and level traversal in *Drizzlet*. The core design pillar of *Drizzlet* is **mechanical asymmetry**: the game features 8 playable alien species, each possessing a completely distinct locomotion system. To accommodate this, the procedural level generator utilizes a specialized validation pipeline to guarantee traversability for all selected species.

---

## 1. Playable Alien Species & Locomotion Systems

### Overview Matrix

| Species | Archetype | Core Locomotion Style | Unique Active Ability | Mass Class | Primary Environmental Interface |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Myxophage** | Fluidic Blob | Viscous Rolling & Squeezing | Membrane Fission | Light (variable) | Capillary Vents & Gratings |
| **Scolopendrid** | Centipede | Multi-Legged Wall-Walking | Chitin Anchor | Heavy | Ceilings & Overhangs |
| **Pterovelum** | Glider | Aerodynamic Gliding & Flapping | Thermal Uplift | Light | Open Chasms & Draft Vents |
| **Adhesipod** | Sticky Gecko | Directional Wall-Adhesion | Chromatophore Camouflage | Medium-Light | Slick Sheer Surfaces |
| **Saltator** | Spring-Leg | Elastic High-Jumping | Seismic Impact | Medium-Heavy | Vertically Tiered Platforms |
| **Bathynaut** | Cephalojet | Aquatic Jet Propulsion | Cavitation Shockwave | Medium | Flooded Channels & Waterfalls |
| **Geo-Borer** | Worm | Peristaltic Soil Burrowing | Subterranean Sonar | Heavy | Soft Earth & Sedimentary Veins |
| **Glossa-Raptor** | Climber | Elastic Grapple-Tongue Swing | Lasso-Pull / Whip-Trigger | Medium | Ceiling Anchors & Exposed Pipes |

---

### Detailed Species Deep Dives

```mermaid
graph TD
    A[Player Input] --> B{Active Species}
    B -->|Myxophage| C[Fluid Solver / Viscous Rolling]
    B -->|Scolopendrid| D[Leg IK Solver / Surface Alignment]
    B -->|Pterovelum| E[Aerodynamic Lift/Drag Glide]
    B -->|Adhesipod| F[Micro-Spatula Surface Grip]
    B -->|Saltator| G[Elastic Jump Charge & Recoil]
    B -->|Bathynaut| H[Hydrodynamic Jet Thrust]
    B -->|Geo-Borer| I[Peristaltic Soil Boring]
    B -->|Glossa-Raptor| J[Hooke's Law Elastic Swing]
```

#### 1. Myxophage (*Amorphus Visco* - The Mucilag-X8 "Gloop")
*   **Morphology:** A semi-cohesive, non-Newtonian fluid blob organized around a dense, floating central nucleus. Lacks a rigid skeleton. Can dynamically alter its surface tension and viscosity.
*   **Lore:** Hailing from the deep silt swamps of Gliese 667Cc, the Myxophage is a colonial single-celled super-organism. It navigates environments by pulling its fluid mass through capillary pressure, feeding on microbes trapped in sedimentary layers.
*   **Unique Ability - Membrane Fission:** The player can split a portion of their volume (up to 50%) to leave as a stationary pressure plate depressor or decoy. Alternatively, the player can compress their volume down to 10% of normal size to squeeze through tiny drainage pipes and gratings, though they cannot jump or attack in this state.
*   **Locomotion Physics:**
    *   **Viscous Rolling:** Instead of a rigid sphere collider, the Myxophage is modeled as a soft-body mass-spring system (a central rigid body core surrounded by 16 circumferential mass points connected by radial and angular spring-dampers).
    *   **Deformation & Squeezing:** When entering a tunnel of width $W < W_{\text{rest}}$, the radial springs compress. The lateral scale of the mesh matches the tunnel boundary:
        $$S_{\text{lateral}} = \frac{W}{W_{\text{rest}}}$$
        To conserve volume, the longitudinal axis stretches proportionally:
        $$S_{\text{longitudinal}} = \frac{V_{\text{total}}}{S_{\text{lateral}}^2}$$
    *   **Surface Adhesion:** The blob adheres to surfaces with a sticky coefficient $\mu_s$. When sliding on walls, gravity's effective downward acceleration is dampened by internal shear resistance:
        $$a_y = g - \left(\frac{\eta \cdot v_y}{m \cdot h}\right)$$
        where $\eta$ is the fluid viscosity, $v_y$ is the vertical velocity, $m$ is the mass, and $h$ is the boundary layer thickness.

#### 2. Scolopendrid Strider (*Myriapod-9*)
*   **Morphology:** Elongated, segmented chitinous exoskeleton with 24 independent, needle-pointed legs. Highly flexible segmented spine allows for extreme contortion.
*   **Lore:** Native to the dense cavern systems of Kepler-186f, the Scolopendrid Strider is a predatory arthropod that hunts on cave ceilings, dropping down on unsuspecting prey.
*   **Unique Ability - Chitin Anchor:** The strider locks all 24 claws into the terrain, becoming completely immune to knockback, wind currents, and gravity. While anchored, it can act as a bridge for lighter teammates or pull heavy machinery.
*   **Locomotion Physics:**
    *   **Procedural Inverse Kinematics (IK):** Legs are grouped into 12 pairs. A raycast is projected from each segment's shoulder joint along the local down/outward vector. The target leg position is updated using a step-threshold swing phase. If a leg is within the step range, an analytical 2-joint IK solver positions the limb on the surface.
    *   **Segment Orientation Alignment:** The body consists of 6 connected rigid segments linked by 3DOF spring joints. The local up-vector of segment $i$ is calculated as the average surface normal of its supporting legs:
        $$\vec{N}_i = \frac{1}{|K_i|} \sum_{k \in K_i} \vec{n}_k$$
        where $K_i$ is the set of active leg contacts for segment $i$, and $\vec{n}_k$ is the normal at contact point $k$.
    *   **Inverted Traversal:** The strider can walk upside down on ceilings. Traversal is permitted as long as the number of active leg contacts $N_{\text{legs}} \ge 6$. If contacts drop below 6, gravity overrides and initiates a freefall.

#### 3. Pterovelum (*Aero-Velum "Vesper"*)
*   **Morphology:** Ultra-lightweight hollow bone structure. A thin, vascular, leathery membrane (patagium) extends from the forelimbs to the hindlegs. Possesses small clawed digits for climbing vertical walls before takeoff.
*   **Lore:** The Pterovelum inhabit the high canopy layers and open gas vents of the forested moon Pandora-B. They rely on thermal plumes to stay airborne indefinitely without expending metabolic energy.
*   **Unique Ability - Thermal Uplift & Dive Slam:** When positioned over a heat source or thermal vent, the Pterovelum gains an upward acceleration boost. Conversely, entering a steep dive transfers gravitational potential energy into forward kinetic velocity, culminating in a shockwave slam when colliding with the ground.
*   **Locomotion Physics:**
    *   **Gliding Aerodynamics:** Lift ($L$) and Drag ($D$) are calculated dynamically based on the glide angle $\theta$ and speed $v$:
        $$L = \frac{1}{2} \rho v^2 A C_L(\alpha)$$
        $$D = \frac{1}{2} \rho v^2 A C_D(\alpha)$$
        where $\rho$ is air density, $A$ is membrane surface area, $\alpha$ is the angle of attack, $C_L$ is the lift coefficient, and $C_D$ is the drag coefficient.
    *   **Stall Conditions:** If the forward velocity drops below the stall threshold $v_{\text{stall}}$:
        $$v_{\text{stall}} = \sqrt{\frac{2 m g}{\rho A C_{L,\text{max}}}}$$
        the lift coefficient drops rapidly ($C_L \to 0$), and the player enters an uncontrollable dive state until velocity is regained or they hit the ground.

#### 4. Adhesipod (*Gekko-Saurian "Tar-Pad"*)
*   **Morphology:** Low-slung reptilian body with specialized wide toe pads covered in billions of microscopic keratinous setae. Long prehensile tail used for rotational stabilization during jumps.
*   **Lore:** The Adhesipod evolved in the rain-slicked glass-rock cliffs of Tau Ceti e. Their unique molecular adhesion allows them to walk on vertical plates of polished obsidian or wet metal.
*   **Unique Ability - Chromatophore Camouflage:** By standing completely still on any surface, the Adhesipod matches its skin pattern to the surface texture, entering a stealth state that renders it invisible to optical sensors.
*   **Locomotion Physics:**
    *   **Van der Waals Molecular Adhesion:** Unlike the Scolopendrid which needs porous surface cracks, the Adhesipod adheres to completely smooth materials. Adhesion is directional. The grip force $F_{\text{grip}}$ is maximized when pulling parallel to the direction of the toe-pad setae:
        $$F_{\text{grip}} = F_{\text{adhesion}} \cdot \max(0, \hat{d}_{\text{pull}} \cdot \hat{s}_{\text{pad}})$$
        where $\hat{d}_{\text{pull}}$ is the tension direction vector and $\hat{s}_{\text{pad}}$ is the pad's alignment direction.
    *   **Slope Transitioning:** The character controller projects a sphere-cast to detect slope transitions. When moving from a horizontal floor to a vertical wall, the controller interpolates the local gravity vector toward the surface normal:
        $$\vec{g}_{\text{eff}} = \vec{g} \cdot (1 - \lambda) - \vec{n}_{\text{wall}} \cdot g \cdot \lambda$$
        where $\lambda \in [0, 1]$ represents the surface contact weight.

#### 5. Saltator (*Podolump "Salto"*)
*   **Morphology:** Heavy, pear-shaped body. The upper torso is small, but the lower limbs consist of massive, hydraulic-like leg joints bound by thick elastic tendons.
*   **Lore:** Evolving on the high-gravity world of HD 40307g, the Saltator developed hyper-dense musculature to overcome immense gravitational drag. They travel in massive, earth-shaking leaps across rocky plateaus.
*   **Unique Ability - Seismic Impact:** A high-altitude landing causes a kinetic shockwave that fractures weak floor tiles, damages enemies in a radius $R \propto h_{\text{fall}}$, and triggers physics interactions on nearby objects.
*   **Locomotion Physics:**
    *   **Elastic Spring Charging:** Holding the jump input initiates a charging state. The leg spring compresses, storing potential energy $E_p$:
        $$E_p = \frac{1}{2} k (\Delta x)^2$$
        where $k$ is the tendon spring constant and $\Delta x$ is the compression displacement. Release of the button converts this into kinetic energy, launching the player with initial velocity:
        $$v_{\text{launch}} = \sqrt{\frac{k (\Delta x)^2}{m}}$$
    *   **Suspension Landing:** Upon landing from a high jump, the Saltator cannot move immediately. The legs act as heavy shock absorbers, undergoing a forced damping compression phase described by:
        $$m \ddot{y} + c \dot{y} + k y = 0$$
        where $c$ is the damping coefficient. During this recovery time $t_{\text{recover}} \propto v_{\text{impact}}$, movement speed is reduced to zero, requiring careful trajectory planning.

#### 6. Bathynaut (*Siphon-Nautilus "Cephalojet"*)
*   **Morphology:** Hydrodynamic, muscular mantle enclosing a high-volume water cavity. A steerable, flexible siphon nozzle protrudes from the front. Outfitted with multiple auxiliary tentacles for gripping submerged terrain.
*   **Lore:** Deep-sea scavengers from the oceanic world Europa-Prime. The Bathynaut utilizes jet propulsion to dart through high-pressure trenches, filtering particulate organic matter.
*   **Unique Ability - Cavitation Shockwave:** Rapidly expelling all internal water reserves creates a localized high-pressure cavitation bubble. This generates a brief, massive propulsion boost (150% speed) and stuns any entity directly behind the jet nozzle.
*   **Locomotion Physics:**
    *   **Jet Propulsion:** Thrust is generated by ejecting water mass:
        $$\vec{F}_{\text{thrust}} = \dot{m} \cdot \vec{v}_{\text{exhaust}}$$
        where $\dot{m}$ is the mass flow rate of water, and $\vec{v}_{\text{exhaust}}$ is the exhaust velocity vector controlled by player aiming input.
    *   **Fluid Drag:** The underwater movement is subject to quadratic fluid resistance:
        $$\vec{F}_{\text{drag}} = -\frac{1}{2} C_d \rho A \|\vec{v}\| \vec{v}$$
    *   **Terrestrial Crawling:** When out of water, the Bathynaut experiences extreme friction ($\mu_k = 1.2$) and lacks jet thrust. It must pull itself slowly along the floor using its tentacles, draining its water reservoir over time.

#### 7. Geo-Borer (*Annelid-Driller "Solem"*)
*   **Morphology:** Cylindrical worm-like body segmented into muscular rings. The head is a rotating, diamond-hard chitinous boring crown that can grind solid materials.
*   **Lore:** Subterranean engineers of the arid mining world Kepler-452b. The Geo-Borer burrows miles beneath the crust to construct complex thermal hive complexes, rarely visiting the surface.
*   **Unique Ability - Subterranean Sonar:** While burrowed, the Geo-Borer is blind to standard light but can emit low-frequency acoustic sweeps to reveal nearby hollow tunnels, ore veins, hazards, and moving entities through solid rock.
*   **Locomotion Physics:**
    *   **Peristaltic Crawling:** Movement is driven by longitudinal and circular muscle contractions. The velocity is modeled as a wave propagating along the body segments:
        $$v_{\text{crawl}} = f \cdot \lambda \cdot (1 - s)$$
        where $f$ is contraction frequency, $\lambda$ is wave length, and $s$ is the slippage factor against the tunnel wall.
    *   **Soil Boring:** The Geo-Borer can transition seamlessly from open air into burrowable substrates (dirt, mud, loose sand, gravel). When boring, the max speed is scaled by the material density $\rho_{\text{soil}}$:
        $$v_{\text{bore}} = v_{\text{max}} \cdot \left(1 - \frac{\rho_{\text{soil}}}{\rho_{\text{limit}}}\right)$$
        If it hits bedrock or reinforced titanium plating ($\rho_{\text{soil}} \ge \rho_{\text{limit}}$), the drill bounces off, transferring a recoil impulse to the player.

#### 8. Glossa-Raptor (*Chameleon-X "Lash"*)
*   **Morphology:** Lightweight, quad-pedal stance with a highly specialized hyoid bone apparatus. The mouth contains a coiled, muscular, mucus-coated tongue capable of rapid acceleration.
*   **Lore:** Native to the dense, low-gravity jungle columns of Gilese 581d. The Glossa-Raptor swings through high canopy layers, catching airborne insects with its elastic tongue.
*   **Unique Ability - Tongue Lash & Whip-Trigger:** The tongue can hook onto grapple points, but can also be used to grab distant physics objects (barrels, boxes, debris) and pull them toward the player, or trigger buttons and levers from a distance.
*   **Locomotion Physics:**
    *   **Hooke's Law Grapple:** When the tongue attaches to a grapple anchor, the connection is treated as an elastic spring-damper cable:
        $$\vec{F}_{\text{tongue}} = \left[ -k_{\text{tongue}} (L - L_{\text{rest}}) - c_{\text{tongue}} \frac{dL}{dt} \right] \hat{u}_{\text{tongue}}$$
        where $L$ is the current tongue length, $L_{\text{rest}}$ is the target length, and $\hat{u}_{\text{tongue}}$ is the unit vector pointing toward the anchor.
    *   **Swing Dynamics:** The player can spool or unspool the tongue length using vertical inputs, altering $L_{\text{rest}}$ to adjust the swing radius and gain angular momentum:
        $$\tau = I \alpha = r \times \vec{F}_{\text{gravity}}$$

---

## 2. Procedural Level Generation & Solvability Rules

A major technical challenge in *Drizzlet* is generating procedurally randomized levels that are completely traversable (solvable) from Start to Goal for any arbitrary player species selection, despite their vastly different locomotion boundaries.

```
+--------------------------------------------------------------+
|                Level Generator Pipeline                      |
+--------------------------------------------------------------+
| 1. Macro-Graph Generation (Node/Edge layout)                |
|    - Nodes: Rooms                                            |
|    - Edges: Traversability tags                              |
+--------------------------------------------------------------+
                               |
                               v
+--------------------------------------------------------------+
| 2. Micro-Room Layout Placement (WFC / Templates)             |
|    - Inject room structures, hazards, and basic structures    |
+--------------------------------------------------------------+
                               |
                               v
+--------------------------------------------------------------+
| 3. Multi-Agent Pathfinding Validation (MAPV)                |
|    - Simulate paths for all 8 species using custom solvers   |
|    - Detect blockages & identify bottleneck rooms            |
+--------------------------------------------------------------+
                               |
            +------------------+------------------+
            | Solvability Failed                  | Solvability Passed
            v                                     v
+------------------------------------+  +----------------------+
| 4. Dynamic Affordance Insertion    |  | 5. Output Level      |
|    - Spawn grapple points          |  |    (Build/Serialize) |
|    - Add soft soil paths           |  +----------------------+
|    - Flood water tunnels           |
|    - Open ceiling crawlspaces      |
+------------------------------------+
                               |
                               +--> Loop back to Step 3
```

### The Generation Pipeline

#### Phase 1: Macro-Graph Generation
The generator first designs a macro-structure of the level as an abstract graph $G = (V, E)$, where each vertex $v \in V$ represents a room volume, and each edge $e \in E$ represents a physical connection (doorway, shaft, vent).
*   Edges are tagged with locomotion requirements based on their verticality, length, and shape:
    *   `Tag_Vertical`: Requires climbing (Scolopendrid, Adhesipod), jumping (Saltator), flying (Pterovelum), or grappling (Glossa-Raptor).
    *   `Tag_HorizontalChasm`: Requires flying (Pterovelum) or grappling (Glossa-Raptor).
    *   `Tag_MicroPassage`: Requires fluid deformation (Myxophage).
    *   `Tag_Subterranean`: Requires burrowing (Geo-Borer).
    *   `Tag_Flooded`: Requires swimming (Bathynaut).
*   The macro-generator ensures that the sub-graph containing only the edges compatible with the player's active species contains at least one valid path from the Start node to the Goal node.

#### Phase 2: Micro-Room Layout Placement
Once the macro-graph is finalized, concrete room layouts are populated using Wave Function Collapse (WFC) and pre-designed structural templates. Each template possesses localized exit/entry sockets and metadata declaring its default traversability profile.

#### Phase 3: Multi-Agent Pathfinding Validation (MAPV)
Before compiling the level, a background simulation executes a pathfinding agent for each species. The solver uses a localized navigation mesh containing special node types:

*   **Normal Walk Node:** Standard ground navigation.
*   **Ceiling Node:** Accessible only to species with ceiling-walk tags (Scolopendrid).
*   **Adhesion Wall Node:** Accessible to Adhesipods and Scolopendrids.
*   **Grapple Target Node:** Spherical volumes near ceiling fixtures. Glossa-Raptor can form links between these.
*   **Air Glide Field:** Large empty spaces. Pterovelum can link enter-nodes to exit-nodes if height constraints allow a downward trajectory slope of at least $\theta_{\text{glide}} = 12^\circ$.
*   **Burrow Tube:** Solid zones flagged as drillable rock. Accessible only to Geo-Borers.
*   **Flooded Conduit:** Water volumes. Accessible to Bathynauts; hazardous or inaccessible to others.

#### Phase 4: Dynamic Environmental Feature Spawner (Affordance Adaption)
If the MAPV agent reports that a critical path is blocked for a specific species, the level compiler executes a **Dynamic Decoration Pass**. It injects specific environmental helpers to bridges the gap.

---

### Environmental Elements Matrix & Injection Rules

The level generator populates the level with standard "affordance tools" based on the local geometry and species validation flags:

| Element | Visual Assets | Associated Species | Injection Trigger Condition | Spawning Rules |
| :--- | :--- | :--- | :--- | :--- |
| **Grapple Hooks** | Exposed glowing roots, hanging metal rings | Glossa-Raptor | MAPV fails on horizontal gap of $> 6\text{m}$ for Climber. | Spawn on ceiling/archway elements directly above the chasm, spaced every $4\text{m}$ to $5\text{m}$ along the gap axis. |
| **Loose Silt Veins** | Sandy cracks, porous clay deposits | Geo-Borer | MAPV detects a solid stone wall blocking a direct detour route. | Replace standard rock voxels with porous sand voxels in a direct tunnel path of diameter $d \ge 1.5\text{m}$. |
| **Vent Pipes** | Rusty industrial metal grates | Myxophage | A standard path is blocked by locked doors requiring security keys. | Spawn a $0.5\text{m} \times 0.5\text{m}$ bypass duct connecting the rooms on either side of the locked barrier. |
| **Thermals / Vents** | Steam jets, heat shimmering vents | Pterovelum | Vertical shaft height $> 8\text{m}$ without climbable walls. | Place steam-emitting floor grates at the bottom of the shaft, applying a vertical force field $F_{\text{up}} = m \cdot (g + 3.0)$. |
| **Slick Run-Walls** | Mossy vertical stone, vertical panels | Adhesipod | Vertical ledge height $> 5\text{m}$ with zero handholds. | Apply smooth material collider tags to the vertical face, allowing wall-running along a flat horizontal vector. |
| **Flooded Pipes** | Water discharge pipes, leaking tanks | Bathynaut | A path requires traversing a highly hazardous fire/acid zone. | Spawn an alternative route flooded with water, sealed by dynamic airlocks on both ends to prevent level flooding. |
| **Chitin Ridges** | Segmented basalt columns, ribbed walls | Scolopendrid | Overhanging roof ceiling transitions with steep $> 110^\circ$ angles. | Inject textured stone surfaces containing microscopic notches, allowing Scolopendrid leg attachments to register. |

---

### Pathfinding Solvability Verification Algorithm (Pseudocode)

Below is the verification loop run on the background thread during level assembly.

```python
class NavigationNode:
    def __init__(self, position, type_flag):
        self.position = position          # Vector3
        self.type_flag = type_flag        # e.g., WALK, WALL, CEILING, WATER, SILT, GRAPPLE
        self.neighbors = []               # List of NavigationNode references

class SpeciesLocomotionCapabilities:
    def __init__(self, species_type):
        self.type = species_type
        # Allowed node-type traversals
        self.can_use_ground = True
        self.can_use_wall = (species_type in ["Adhesipod", "Scolopendrid"])
        self.can_use_ceiling = (species_type in ["Scolopendrid"])
        self.can_use_water = (species_type in ["Bathynaut"])
        self.can_use_silt = (species_type in ["Geo-Borer"])
        self.can_use_grapple = (species_type in ["Glossa-Raptor"])
        self.can_squeeze = (species_type in ["Myxophage"])
        
        # Physical dimensional limits
        self.max_step_height = 0.5 if species_type != "Saltator" else 2.5
        self.max_gap_jump = 2.0 if species_type != "Saltator" else 12.0
        self.required_clearance_diameter = 0.3 if species_type == "Myxophage" else 1.8

def verify_level_solvability(level_graph, active_species_list):
    """
    Validates that a path exists from the level entry to exit for all active species.
    If a species fails, returns the bottleneck node and the failing species.
    """
    start_node = level_graph.get_start_node()
    end_node = level_graph.get_end_node()
    
    for species in active_species_list:
        capabilities = SpeciesLocomotionCapabilities(species)
        path = find_astar_path(start_node, end_node, capabilities)
        
        if path is None:
            # Path failed. Identify where the graph severed
            bottleneck = diagnose_bottleneck(start_node, end_node, capabilities)
            return {
                "success": False,
                "failing_species": species,
                "bottleneck_location": bottleneck.position,
                "required_affordance": get_required_affordance_tag(species)
            }
            
    return {"success": True}

def find_astar_path(start, goal, capabilities):
    open_set = []
    open_set.append((0, start))
    came_from = {}
    g_score = {start: 0}
    f_score = {start: distance(start, goal)}
    
    while open_set:
        # Get node with lowest f_score
        open_set.sort(key=lambda x: x[0])
        current = open_set.pop(0)[1]
        
        if current == goal:
            return reconstruct_path(came_from, current)
            
        for neighbor in current.neighbors:
            if not is_traversable_node(current, neighbor, capabilities):
                continue
                
            tentative_g_score = g_score[current] + distance(current, neighbor)
            if neighbor not in g_score or tentative_g_score < g_score[neighbor]:
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g_score
                f_score[neighbor] = tentative_g_score + distance(neighbor, goal)
                if neighbor not in [x[1] for x in open_set]:
                    open_set.append((f_score[neighbor], neighbor))
                    
    return None # Unsolvable

def is_traversable_node(from_node, to_node, cap):
    # Check clearance dimensions
    if to_node.clearance < cap.required_clearance_diameter:
        if not (cap.can_squeeze and to_node.clearance >= 0.3):
            return False
            
    # Check traversal flags
    if to_node.type_flag == "WATER" and not cap.can_use_water:
        return False
    if to_node.type_flag == "SILT" and not cap.can_use_silt:
        return False
    if to_node.type_flag == "CEILING" and not cap.can_use_ceiling:
        return False
    if to_node.type_flag == "WALL" and not cap.can_use_wall:
        return False
    if to_node.type_flag == "GRAPPLE" and not cap.can_use_grapple:
        return False
        
    # Check verticality jump heights
    dy = to_node.position.y - from_node.position.y
    dxz = distance_2d(from_node.position, to_node.position)
    
    if dy > cap.max_step_height:
        # Check if it requires a jump across a horizontal distance
        if dxz > cap.max_gap_jump:
            return False
        # If it's a sheer vertical cliff, only climbers/flyers/jumpers can scale it
        if dy > cap.max_step_height and not (cap.can_use_wall or cap.can_use_grapple or cap.type == "Pterovelum"):
            return False
            
    return True
```

---

## 3. Player Controls, Physics, and Momentum Integration

Movement in *Drizzlet* relies heavily on physics-based inertia, offering satisfying kinetic transitions between locomotion states.

### Movement State Machine

The character controller cycles through states based on input flags, environmental collision vectors, and velocities.

```
       +------------+
       |   Spawn    |
       +------------+
             |
             v
       +------------+ <-------------------+
 +---> |    IDLE    |                     |
 |     +------------+                     |
 |       |        ^                       |
 |       v        |                       |
 |     +------------+                     |
 |     |  WALKING   | --------------------+
 |     +------------+                     |
 |       |        ^                       |
 |       v        |                       |
 |     +------------+                     |
 |     |  AIRBORNE  | --------------------+
 |     +------------+                     |
 |       |        ^                       |
 |       +----+---+                       |
 |            |                           |
 |            +-------------+             |
 |                          |             |
 |                          v             |
 |                    +------------+      |
 |                    | SPECIALTY  | -----+
 |                    |  LOCOMO    | (Swim, Glide, Burrow, Swing)
 |                    +------------+
 |                          |
 +--------------------------+
```

| State | Primary Transitions | Conditions | Physics Override Rules |
| :--- | :--- | :--- | :--- |
| **Idle** | $\to$ Walking | Ground contact + Move Input $|I| > 0$. | Apply static friction $\mu_s$. Gravity fully active. |
| **Walking** | $\to$ Airborne | Ground contact lost OR Jump input triggered. | Custom slope-matching rotation forces. Kinetic friction $\mu_k$. |
| **Airborne**| $\to$ Specialty (Glide) | Fall velocity $v_y < 0$ + Glider holding jump. | Apply drag coefficient $C_d$. Yaw/Pitch input scales lift vector. |
| **Airborne**| $\to$ Specialty (Swing) | Grapple tongue raycast hits anchor + trigger press. | Hooke's Law constraint active. Transfer linear velocity to angular velocity. |
| **Walking** | $\to$ Specialty (Burrow)| Contact with Silt mesh + Boring input held. | Scale gravity by $0.1$. Zero drag; velocity clamped by soil density. |
| **Airborne**| $\to$ Specialty (Swim) | Sphere-cast detects water volume entrance. | Trigger fluid buoyancy factor. Apply quadratic fluid drag. |

---

### Momentum Transfer Rules

To maintain high kinetic flow, velocity vectors are preserved and transformed when shifting between locomotion states:

#### 1. Fluidic Ejection (Water to Air Transition)
When a **Bathynaut** swims at high speed and exits the surface of a body of water, its fluid velocity vector $\vec{v}_{\text{water}}$ is directly transferred to the airborne state:
$$\vec{v}_{\text{air}} = \vec{v}_{\text{water}} \cdot (1 - \text{surface\_surface\_tension\_drag\_coefficient})$$
This allows the swimmer to launch themselves over obstacles by building momentum underwater.

#### 2. Conservation of Gliding Momentum (Glide to Slide Transition)
When the **Pterovelum** lands on a downward slope at velocity $\vec{v}_{\text{glide}}$, the vertical speed is projected onto the slope tangent rather than zeroed out, converting the glide into a high-speed ground slide:
$$\vec{v}_{\text{slide}} = \vec{v}_{\text{glide}} - (\vec{v}_{\text{glide}} \cdot \vec{n}_{\text{slope}}) \vec{n}_{\text{slope}}$$
$$\text{If } \theta_{\text{slope}} > 15^\circ, \text{ apply slide friction } \mu_{\text{slide}} = 0.05 \text{ instead of walk friction } \mu_k.$$

#### 3. Pendulum Release (Swing to Jump Transition)
When the **Glossa-Raptor** releases its grapple tongue during a swing, the centrifugal momentum is fully retained:
$$\vec{v}_{\text{release}} = \vec{\omega} \times \vec{r} + \vec{v}_{\text{pull}}$$
where $\vec{\omega}$ is the angular velocity of the swing, $\vec{r}$ is the grapple cable vector, and $\vec{v}_{\text{pull}}$ is the linear rope contraction rate. An additional forward vector boost is granted if released at the lowest point of the arc.

---

### Controller Input & Physics Configuration

The engine reads user inputs through a unified controller script, performing vector math to translate camera directions into relative physical forces.

```
       +-----------------------------------+
       |       Player Controller           |
       +-----------------------------------+
       | - Input Buffer: 0.15s (10 frames) |
       | - Axis deadzones: 0.10            |
       +-----------------------------------+
                         |
      +------------------+------------------+
      |                                     |
      v                                     v
+-----------------------------+       +-----------------------------+
|    Camera-Relative Vector   |       |      Directional Math       |
|  - Forward/Right projection |       |  - Surface normal alignment |
|  - Dynamic gravity skew     |       |  - Velocity projection      |
+-----------------------------+       +-----------------------------+
```

```csharp
// Example Unity C# Physics Controller Script fragment illustrating alignment math
using UnityEngine;

[RequireComponent(typeof(Rigidbody))]
public class AlienLocomotionController : MonoBehaviour
{
    [Header("Base Settings")]
    public float baseMovementSpeed = 8f;
    public float accelerationRate = 12f;
    public float decelerationRate = 8f;
    public float gravityMultiplier = 1.0f;

    [Header("Input Buffer")]
    public float inputBufferDuration = 0.15f; // 150ms jump buffering window
    private float jumpBufferTimer = 0f;

    private Rigidbody rb;
    private Vector3 movementInput;
    private bool jumpRequest = false;
    private Vector3 currentSurfaceNormal = Vector3.up;

    void Awake()
    {
        rb = GetComponent<Rigidbody>();
        rb.useGravity = false; // Custom gravity calculation
    }

    void Update()
    {
        // Read Inputs
        float x = Input.GetAxisRaw("Horizontal");
        float z = Input.GetAxisRaw("Vertical");
        movementInput = new Vector3(x, 0, z).normalized;

        if (Input.GetButtonDown("Jump"))
        {
            jumpBufferTimer = inputBufferDuration;
        }

        if (jumpBufferTimer > 0f)
        {
            jumpRequest = true;
            jumpBufferTimer -= Time.deltaTime;
        }
        else
        {
            jumpRequest = false;
        }
    }

    void FixedUpdate()
    {
        ApplyGravity();
        
        // Calculate Camera Relative Move Direction
        Vector3 camForward = Camera.main.transform.forward;
        Vector3 camRight = Camera.main.transform.right;
        camForward.y = 0;
        camRight.y = 0;
        camForward.Normalize();
        camRight.Normalize();

        Vector3 targetDirection = (camForward * movementInput.z + camRight * movementInput.x);

        // Project target velocity onto current surface slope
        Vector3 projectedVelocity = Vector3.ProjectOnPlane(targetDirection * baseMovementSpeed, currentSurfaceNormal);
        
        // Horizontal force correction
        Vector3 velocityDiff = projectedVelocity - Vector3.ProjectOnPlane(rb.velocity, currentSurfaceNormal);
        float accel = movementInput.magnitude > 0.01f ? accelerationRate : decelerationRate;
        
        rb.AddForce(velocityDiff * accel, ForceMode.Acceleration);

        if (jumpRequest && IsGrounded())
        {
            ExecuteJump();
        }
    }

    private void ApplyGravity()
    {
        Vector3 customGravity = Physics.gravity * gravityMultiplier;
        rb.AddForce(customGravity, ForceMode.Acceleration);
    }

    private void ExecuteJump()
    {
        jumpRequest = false;
        jumpBufferTimer = 0f;
        
        // Jump force pointing away from the surface normal to prevent gluing during wall jumps
        float jumpVelocity = Mathf.Sqrt(2f * 3.5f * Mathf.Abs(Physics.gravity.y)); // targets a 3.5m height
        rb.velocity = Vector3.ProjectOnPlane(rb.velocity, currentSurfaceNormal); // Kill normal-aligned velocity
        rb.AddForce(currentSurfaceNormal * jumpVelocity, ForceMode.VelocityChange);
    }

    private bool IsGrounded()
    {
        RaycastHit hit;
        if (Physics.Raycast(transform.position, -currentSurfaceNormal, out hit, 1.1f))
        {
            currentSurfaceNormal = hit.normal;
            return true;
        }
        currentSurfaceNormal = Vector3.up;
        return false;
    }
}
```

---

## 4. Conclusion and Synthesis

The dynamic interaction between **Asymmetric Alien Locomotion Systems** and the **Procedural Level Generator** forms the mechanical heart of *Drizzlet*. By ensuring every generation seed is processed through a multi-agent A* solver check, the game guarantees that players are never blocked by procedurally spawned architecture, regardless of whether they choose the fluidic Myxophage, the elastic Saltator, or the grapple-wielding Glossa-Raptor. 

This design establishes a flexible and extensible codebase, enabling new species to be integrated by simply expanding the capabilities structure and updating the dynamic decoration pass parameters.
