# Drizzlet: Master Game Design Document
**Exhaustive Technical & Systems Architecture Specification**  
**Version:** 1.0.0  
**Target Platform:** PC (Python/Pygame Engine Core)  

---

## 1. Executive Summary & Design Vision

*Drizzlet* is a systemic 2D survival action-platformer set in a hyper-reactive, rain-drenched subterranean alien ecosystem. Modeled after the mechanical density and environmental hostility of games like *Rain World*, *Drizzlet* shifts the survival-platformer paradigm by introducing **extreme mechanical asymmetry**. The player does not control a single standardized avatar; instead, they choose from **8 distinct alien species**, each possessing a fundamentally unique biological morphology, locomotion style, and suite of physical abilities.

```mermaid
graph TD
    Player[Player Choice: 8 Species] --> Engine[Drizzlet Game Engine]
    World[Infinite Procedural World] --> Engine
    Eco[Dynamic Simulated Ecosystem] --> Engine
    Combat[Physics-Based Combat & Survival] --> Engine
    
    Engine --> Run[Pygame Runtime Environment]
```

### Core Design Pillars
1. **Mechanical Asymmetry:** Every playable species interacts with the physics engine, collision boundaries, and level geometry through customized mathematical locomotion controllers (ranging from non-Newtonian soft-body fluid dynamics to molecular wall adhesion).
2. **Physical Materiality:** Hitboxes and abstract numerical combat calculations are replaced by rigid-body simulation. Damage is a function of kinetic energy, angle of attack, structural integrity, and soft-body deformation.
3. **Emergent Ecological Simulation:** Non-player creatures are driven by utility-based AI state machines representing hunger, fear, comfort, and pack dynamics. Creatures possess functional sensory systems (sight cones, acoustic propagation, substrate vibration, and scent diffusion).
4. **Infinite, Solvable Procedural World:** The subterranean expanse is generated deterministically at runtime. A multi-phase procedural pipeline guarantees that the level design is traversable and solvable by all 8 radically different playable species.

---

## 2. The 8 Playable Alien Species

The core gameplay loop centers on adapting to the environment using the specific physical constraints of the chosen organism.

### 2.1 Locomotion & Abilities Matrix

| Species | Archetype | Core Locomotion Style | Unique Active Ability | Mass Class | Environmental Interface | Sub-Doc Link |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Myxophage** | Fluidic Blob | Viscous Rolling & Squeezing | Membrane Fission (Decoy) | Variable | Capillary Vents & Gratings | [locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md#L40) |
| **Scolopendrid** | Centipede | Segmented Wall/Ceiling IK | Chitin Anchor (No-kb) | Heavy | Cavern Ceilings & Roofs | [locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md#L54) |
| **Pterovelum** | Glider | Aerodynamic Gliding / Lift | Thermal Plume Uplift | Light | Open Chasms & Draft Vents | [locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md#L65) |
| **Adhesipod** | Sticky Gecko | Van der Waals Wall-Grip | Chromatophore Stealth | Medium-Light | Polished & Slick Walls | [locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md#L78) |
| **Saltator** | Spring-Leg | Potential Energy Jumping | Seismic Shockwave Slam | Medium-Heavy | Vertically Tiered Platforms | [locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md#L90) |
| **Bathynaut** | Cephalojet | Aquatic Siphon Propulsion | Cavitation Stun Pulse | Medium | Flooded Conduits & Lakes | [locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md#L101) |
| **Geo-Borer** | Worm | Peristaltic Soil Boring | Subterranean Seismic Sonar | Heavy | Soft Earth & Clay Veins | [locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md#L112) |
| **Glossa-Raptor** | Climber | Hooke's Law Tongue Grapple | Whip-Snatch / Lasso-Pull | Medium | Hanging Pipes & Iron Grates | [locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md#L123) |

---

### 2.2 Mathematical Specifications of Locomotion

#### 1. Myxophage (*Amorphus Visco*)
*   **Viscous Physics:** Modeled as a central rigid core surrounded by 16 circumferential mass points connected by radial and angular spring-dampers. Squeezing through narrow spaces compresses these springs.
*   **Volume Conservation:** When entering a tunnel of width $W < W_{\text{rest}}$, the lateral scale compresses and longitudinal scale stretches to conserve volume:
    $$S_{\text{lateral}} = \frac{W}{W_{\text{rest}}}, \quad S_{\text{longitudinal}} = \frac{V_{\text{total}}}{S_{\text{lateral}}^2}$$
*   **Shear Resistance:** Internal fluid shear resistance dampens gravitational acceleration during wall slides:
    $$a_y = g - \left(\frac{\eta \cdot v_y}{m \cdot h}\right)$$

#### 2. Scolopendrid Strider (*Myriapod-9*)
*   **Procedural Gait & Segment Alignment:** The strider utilizes segmented Forward And Backward Reaching Inverse Kinematics (**FABRIK**) for its 24 legs. The body segments align their orientation with the local average normal of supporting legs:
    $$\vec{N}_i = \frac{1}{|K_i|} \sum_{k \in K_i} \vec{n}_k$$
*   **Inverted Traversal:** Permitted on ceilings as long as active contacts $N_{\text{legs}} \ge 6$.

#### 3. Pterovelum (*Aero-Velum*)
*   **Gliding Model:** Lift ($L$) and Drag ($D$) are calculated dynamically based on glider velocity $\vec{v}$ and angle of attack $\alpha$:
    $$L = \frac{1}{2} \rho v^2 A C_L(\alpha), \quad D = \frac{1}{2} \rho v^2 A C_D(\alpha)$$
*   **Stall Threshold:** Falling below the minimum speed causes immediate loss of lift:
    $$v_{\text{stall}} = \sqrt{\frac{2 m g}{\rho A C_{L,\text{max}}}}$$

#### 4. Adhesipod (*Gekko-Saurian*)
*   **Van der Waals Adhesion:** Unlike claws, adhesion is purely surface-area dependent. The molecular grip force $F_{\text{grip}}$ is maximized when pulling parallel to the setae alignment:
    $$F_{\text{grip}} = F_{\text{adhesion}} \cdot \max(0, \hat{d}_{\text{pull}} \cdot \hat{s}_{\text{pad}})$$

#### 5. Saltator (*Podolump*)
*   **Elastic Compression Launch:** The potential energy $E_p$ charged in the legs determines the launch velocity:
    $$E_p = \frac{1}{2} k (\Delta x)^2 \implies v_{\text{launch}} = \sqrt{\frac{k (\Delta x)^2}{m}}$$
*   **Suspension Landing:** High fall impacts require a forced recovery compression phase to damp momentum:
    $$m \ddot{y} + c \dot{y} + k y = 0$$

#### 6. Bathynaut (*Cephalojet*)
*   **Siphon Jet Thrust:** Propulsion is driven by expelling water mass ($m_w$) at exit velocity ($v_e$). Net thrust is calculated via conservation of momentum:
    $$F_{\text{thrust}} = \dot{m}_w v_e - A_e (p_e - p_a)$$

#### 7. Geo-Borer (*Annelid-Driller*)
*   **Peristaltic Crawling:** Locomotion is achieved by alternating waves of radial expansion (anchoring) and longitudinal contraction (pushing). Boring speed depends on soil density $D_s$ and engine torque $T_m$:
    $$v_{\text{bore}} = v_{\text{max}} \cdot \left(1.0 - \frac{D_s \cdot \mu_{\text{friction}}}{T_m}\right)$$

#### 8. Glossa-Raptor (*Chameleon-X*)
*   **Pendulum Rope Dynamics:** Tongue grappling is modeled as a spring-damper rope constraint (Hooke's Law):
    $$F_{\text{rope}} = -k (L - L_0) - c \dot{L}$$
    Releasing the grapple at the bottom of a pendulum swing transfers angular velocity into horizontal kinetic velocity.

For the full player locomotion physics and control equations, refer to the sub-document: [locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md).

---

## 3. Infinite World & Biome Architecture

*Drizzlet* takes place in an infinite 2D cavern world that is streamed dynamically around the player.

```
+--------------------------------------------------------+
|                  1. SUNKEN CANOPY                      |  (0 to -500m)
+--------------------------------------------------------+
|                 2. CORROSIVE SHALLOWS                  |  (-500 to -1200m)
+--------------------------------------------------------+
|                3. BIOLUMINESCENT DEPTHS                |  (-1200 to -2500m)
+--------------------------------------------------------+
|                 4. CRYSTAL SPIRELAND                   |  (-2500 to -4000m)
+--------------------------------------------------------+
|                  5. WINDSWEPT CHASM                    |  (-4000 to -6000m)
+--------------------------------------------------------+
|                  6. STEAM FISSURES                     |  (-6000m+)
+--------------------------------------------------------+
```

### 3.1 Procedural Generation Pipeline
1.  **Deterministic Hashing:** Local chunk seeds are derived from coordinate hashes to preserve consistency without storing the world on disk:
    $$\text{ChunkSeed} = \text{hash}(C_x \oplus \text{hash}(C_y \oplus \text{GlobalSeed}))$$
2.  **Layered Simplex Noise:**
    *   *Surface Boundary:* Mapped using 1D Fractional Brownian Motion (fBm).
    *   *Subterranean Caves:* Mapped using a 3D Simplex noise field $N_{\text{cave}}(x, y, z)$ where the z-coordinate slowly shifts with depth:
        $$\text{Cave}(x, y) = \text{fBm}_{3D}(x, y, \sin(y \cdot \theta)) > \text{threshold}(y)$$
3.  **Cellular Automata (CA):** Smooths cave geometry using a customized B35678/S45678 rule. Flood-fill passes eliminate isolated, unreachable hollows.
4.  **Wave Function Collapse (WFC):** Integrates structured facilities, pipes, and ruins by resolving Shannon entropy constraints at chunk boundaries.

### 3.2 Biome Specifications

1.  **Sunken Canopy (Depth: $0$ to $-500$):** Light, vegetative biome dominated by canopy wood and hanging vines. High air density increases atmospheric drag ($C_d = 0.15$).
2.  **Corrosive Shallows (Depth: $-500$ to $-1200$):** Caustic biome filled with pools of sulfuric acid. Acid rain slowly degrades equipment and player shell thickness ($T_a$) over time.
3.  **Bioluminescent Depths (Depth: $-1200$ to $-2500$):** Dark indigo subterranean lakes. Water absorbs light rapidly, requiring active organic or mechanical illumination.
4.  **Crystal Spirelands (Depth: $-2500$ to $-4000$):** Prismatic structures that focus light rays. Surfaces have near-zero friction ($\mu_k = 0.02$), making sliding highly effective but climbing difficult.
5.  **Windswept Chasm (Depth: $-4000$ to $-6000$):** Massive vertical voids characterized by strong updrafts and wind shear. Ideal for gliding species, hazardous for heavy walkers.
6.  **Steam Fissures (Depth: $-6000+$):** Geothermal vents, hot magma flows, and superheated steam pockets. Extreme temperatures accelerate hydration loss and cause burn damage.

For structural generation details and biome hazard configurations, refer to: [biomes.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/biomes.md).

---

## 4. Simulated Ecosystem & Creature AI

Creatures in *Drizzlet* are generated programmatically and operate within a simulated food web driven by biological urges.

### 4.1 Procedural Morphology & Skin Shaders
*   **DAG Skeleton:** Skeletons are generated from a 128-bit genome key that defines spine length, limb counts, joint constraints, and attachment points.
*   **Reaction-Diffusion Skin Shaders:** Skin patterns (stripes, spots) are simulated at runtime using a localized Gray-Scott model:
    $$\frac{\partial u}{\partial t} = D_u \nabla^2 u - uv^2 + F(1-u), \quad \frac{\partial v}{\partial t} = D_v \nabla^2 v + uv^2 - (F+k)v$$
*   **Rain-Slick Material Adjustment:** Creature shaders sample a global wetness factor ($W$) to dynamically decrease roughness and increase specular properties during wet weather.

### 4.2 Utility-Based AI Decision Making
Creatures make decisions by evaluating action scores ($S$) based on utility response curves (logistic, exponential decay) mapped to their physiological states (hunger $H$, fear $F$, comfort $C$):

```
State Input (Hunger, Fear, Comfort)
       |
       v
  [Response Curves] ---> Action Scores (S) ---> Selector ---> Current Behavior
```

*   **Action Score Equation:**
    $$S_{\text{feed}} = \frac{1}{1 + e^{-k (H - x_0)}} \cdot (1.0 - S_{\text{flee}})$$
*   **Social Grouping (Boids):** Group-based creatures steer using three standard Boids rules (separation, alignment, cohesion), modified by leader-following states and pack-hunting tactics (ambushing, flanking).

### 4.3 Sensory Mechanics
*   **Sight Cone:** Evaluates dynamic 2D FOV cones, accounting for ambient illumination and target motion velocity.
*   **Acoustic & Vibration Propagation:** Audio events propagate spherical waves through air, which decay based on distance and material absorption. Blind subterranean creatures detect movement solely through substrate-borne shear waves.
*   **Scent Tracking:** Formulated via a 2D cellular grid diffusion-advection equation:
    $$\frac{\partial C}{\partial t} = D \nabla^2 C - \vec{u} \cdot \nabla C - K_{\text{evap}} C$$
    where $C$ is scent concentration and $\vec{u}$ is local wind velocity.

For detailed formulas on creature sensory systems, Gray-Scott parameters, and AI behavior models, see: [ecosystem.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/ecosystem.md).

---

## 5. Combat, Interactables, and Survival Systems

### 5.1 Combat Physics

#### Projectile Penetration vs. Deflection
Damage calculation is determined by kinetic energy and impact angle ($\theta$):
$$E_{pen} = \left(\frac{1}{2} m_p \|\vec{v}_p - \vec{v}_t\|^2\right) \cdot \cos(\theta)$$
*   If $E_{pen} < T_a \cdot \mu_s$, the projectile **deflects** (retaining momentum as an elastic bounce).
*   If $E_{pen} \ge T_a \cdot \mu_s$, the projectile **penetrates** (instantiating a `DistanceJoint2D` to pin the object to the target's ragdoll bone).

#### Latching and Tearing
Melee combat features physical biting. A successful bite attaches the attacker to the target using a joint constraint. Breaking a latch requires rapid directional input reversals (wiggling) to exceed the bite force:
$$F_{escape} = \sum (I_{input} \cdot f_{frequency}) > F_{bite}$$
Breaking free causes tear damage: $D_{tear} = \beta \cdot F_{bite}$.

---

### 5.2 Environmental Items & Flora

*   **Spears:** Physical throwable weapons. Variants include *Bone Spears* (basic kinetic damage), *Spore Spears* (exploding gas clouds), and *Electric Spears* (triggering high-voltage stuns).
*   **Grappling Vines:** Collectible ropes that can be attached to overhead structures to swing across chasms.
*   **Spore Bombs:** Releases gas that blocks creature vision cones and disrupts scent-tracking grids.
*   **Carnivorous Plants:** Passive hazards like *Maw-Ferns* and *Snap-Grasps* that trigger joint traps when stepped on.
*   **Bouncy Spore-Pads:** Plant structures that store kinetic energy, acting as trampolines to launch players upward.

---

### 5.3 Survival & Cycle Mechanics

*   **Metabolic Cycle:** Characters have Calorie ($C$) and Hydration ($H$) meters. Actions (like jumping or boring) scale consumption rates:
    $$\frac{dC}{dt} = -R_{\text{basal}} \cdot (1.0 + \gamma_{\text{exertion}})$$
*   **Shelters and Hibernation:** Safe-zones located throughout the biomes. Entering a shelter with sufficient calories saves player progress and transitions to the next cycle. Entering without enough food triggers a **Starved Cycle**, during which the player suffers reduced agility and permanent death risk.
*   **Attunement Progression:** Gates separating biomes require a minimum Attunement tier (symbolized by glyphs). Players increase attunement by surviving cycles. Dying decreases attunement unless protected by consuming an **Attunement Flower**.
*   **Diurnal Weather Cycles:** Cycles terminate with a severe meteorological storm (e.g., heavy rain in upper biomes, toxic gas in deep chasms). Players must secure shelter before the barometric pressure threshold is crossed, triggering lethal environmental conditions.

For combat code snippets, item parameters, and cycle metabolism equations, refer to: [combat_systems.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/combat_systems.md).

---

## 6. Technical Implementation Blueprint (Pygame)

*Drizzlet*'s architecture is structured to maintain 60 FPS on a single-thread execution loop.

```mermaid
classDiagram
    class GameEngine {
        +run()
        +update()
        +draw()
    }
    class LevelStreamer {
        +LoadQueue
        +SaveQueue
        +ActiveChunks
        +stream_chunks(center_pos)
    }
    class PhysicsWorld {
        +RigidBodies
        +Joints
        +step(dt)
        +resolve_collisions()
    }
    class EcosystemManager {
        +Entities
        +ScentGrid
        +update_ai()
    }
    
    GameEngine --> LevelStreamer
    GameEngine --> PhysicsWorld
    GameEngine --> EcosystemManager
```

### 6.1 Chunk-Based Level Streaming
The world is partitioned into $32 \times 32$ tile chunks. A thread-safe `LevelStreamer` operates three zones relative to the player's position:
1.  **Active Zone (Radius: 2 Chunks):** Full physics collision and AI logic are active.
2.  **Buffer Zone (Radius: 3 Chunks):** Physics calculations are suspended; entities are kept in memory.
3.  **Unload Zone (Radius: >3 Chunks):** Chunks are serialized into binary run-length-encoded (RLE) files (`chunk_{cx}_{cy}.dat`) and cleared from RAM.

### 6.2 Level of Detail (LOD) Optimization
To manage computational costs of simulating hundreds of AI entities in an infinite world, we implement a three-tiered LOD system:
*   **LOD 0 (Active Zone):** Full FABRIK/CCD IK solver execution, active ragdoll PD controllers, and sensor raycasting.
*   **LOD 1 (Buffer Zone):** Skeletons are disabled; physics is simplified to a bounding-box representation. AI state updates are throttled to every 4th frame.
*   **LOD 2 (Unloaded Chunks):** Physics is completely disabled. Movement is simulated via grid-based node transitions (cellular navigation pathfinding) without checking individual collisions.

---

## 7. Sub-Document Reference Links

For granular math, implementation blueprints, pseudocode, and configurations, consult the specialized files:
*   **Ecosystem & Creature Simulation:** [ecosystem.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/ecosystem.md)
*   **World-Building & Infinite Biomes:** [biomes.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/biomes.md)
*   **Playable Species & Locomotion Rules:** [locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md)
*   **Combat, Items & Survival Mechanics:** [combat_systems.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/combat_systems.md)
