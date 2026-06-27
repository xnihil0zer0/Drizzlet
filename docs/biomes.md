# Drizzlet Technical Sub-Design Document: World-Building, Infinite Level Streaming, and Biomes

This document outlines the technical design, algorithms, physical behaviors, and biome structures for the infinite 2D procedurally generated world of **Drizzlet**. Built atop Pygame, the game requires highly optimized, thread-safe systems to ensure seamless level streaming while simulating rich, reactive environments.

---

## 1. Infinite Procedural World Generation Algorithms

Drizzlet's world generation utilizes a deterministic, seed-based pipeline combining layered noise, cellular automata, and Wave Function Collapse (WFC) to generate an infinite subterranean and surface expanse.

```mermaid
graph TD
    A[Seed Input] --> B[PRNG / Hashing Pipeline]
    B --> C[Layered 2D/3D Simplex Noise]
    C --> D[Biome Map Determination]
    C --> E[Base Terrain & Caves]
    E --> F[Cellular Automata Refining]
    D --> G[Structure Placement]
    F --> H[WFC Structure Generation]
    G --> H
    H --> I[Final Chunk Assembly]
```

### 1.1 Seed-Based Generation and Deterministic PRNG
To support infinite, consistent exploration, all procedural generation must be deterministic.
* **Seed Hashing**: A 64-bit integer seed is processed through a hashing function (such as CityHash or a custom MurmurHash3 variant) to initialize the seed-state.
* **Deterministic Coordinate PRNG**: Rather than relying on a global PRNG state which would make generation dependent on the player's path, chunk-specific seeds are derived from the global seed and the chunk's grid coordinates $(C_x, C_y)$:
  $$\text{ChunkSeed} = \text{hash}(C_x \oplus \text{hash}(C_y \oplus \text{GlobalSeed}))$$
* **Local PRNG**: Within each chunk, a local Xoshiro128** generator is seeded with $\text{ChunkSeed}$ to handle local entity spawning, decoration placement, and cellular automata initialization.

### 1.2 Layered Noise (Simplex/Perlin)
Multi-octave Simplex noise is chosen over classic Perlin noise due to its lower computational complexity in higher dimensions and reduced directional artifacts.

#### Biome Selector Maps
Two independent noise channels run at large wavelengths ($\lambda \approx 2048$ tiles) to calculate macro-environmental variables:
1. **Temperature ($T$)**: Simplex Noise $N_{\text{temp}}(x, y)$ mapped to $[0, 1]$.
2. **Moisture/Humidity ($M$)**: Simplex Noise $N_{\text{moist}}(x, y)$ mapped to $[0, 1]$.

Depth ($D$) is determined directly from the vertical coordinate ($y$). Together, $(T, M, D)$ form a 3D coordinate used to sample a Voronoi-diagram-based biome lookup table (LUT).

#### Terrain and Cave Generation
Terrain is generated using Fraction Brownian Motion (fBm) with the following parameters:
* **Octaves**: 6 (for high detail)
* **Lacunarity ($\text{lac}$)**: 2.0 (frequency multiplier per octave)
* **Persistence ($\text{pers}$)**: 0.5 (amplitude multiplier per octave)

$$\text{fBm}(x, y) = \sum_{i=0}^{\text{octaves}-1} \text{amplitude}_i \cdot \text{Noise}(x \cdot \text{frequency}_i, y \cdot \text{frequency}_i)$$

1. **Surface Terrain**: A 1D height boundary $H(x) = \text{fBm}_1(x) \cdot A_{\text{height}} + Y_{\text{sea\_level}}$ divides the surface atmosphere from the subterranean crust.
2. **Subterranean Caves (3D Noise)**: To generate complex, non-vertical caverns (including loops and overhanging ledges), we compute a 3D Simplex noise field $N_{\text{cave}}(x, y, z)$. By setting $z$ as a slowly shifting coordinate based on depth, we get:
   $$\text{Cave}(x, y) = \text{fBm}_{3D}(x, y, \sin(y \cdot \theta)) > \text{threshold}(y)$$
   The $\text{threshold}(y)$ decreases with depth, leading to wider, more open cavern systems in the deeper biomes.

### 1.3 Cellular Automata (CA) for Caves
While noise generates macro cave structures, Cellular Automata are applied locally to smooth out jagged edges, create natural tunnels, and simulate pocketed cave networks.

* **Simulation Grid**: A binary grid of $1$ (Solid Tile) and $0$ (Empty Space).
* **Ruleset (B35678/S45678)**: A tile is born (becomes solid) if it has between 3 and 8 solid neighbors. A tile survives if it has between 4 and 8 solid neighbors.
* **Initialization**: The grid is initialized by combining the output of the Simplex cave generator with a uniform random noise filter (e.g., $45\%$ fill rate for regions where $N_{\text{cave}} > \text{threshold}$).
* **Iteration Pipeline**:
  1. 3 iterations of the standard rule to smooth and fill isolated pockets.
  2. 2 iterations of a secondary smoothing rule (where a tile becomes solid only if it has $\ge 5$ solid neighbors) to eliminate single-tile floating pillars.
  3. **Flood-Fill Filtering**: A flood-fill algorithm runs on the empty space. Any isolated air pocket below a size threshold of $64$ tiles is backfilled with solid rock to prevent unreachable hollow spaces.

### 1.4 Wave Function Collapse (WFC) for Structures
WFC is used to generate complex, tile-based ruins, pipe networks, and industrial facility rooms across chunks, ensuring strict adjacency rules are obeyed without manual design.

* **Tile Model**: Overlapping or tiled model with a defined set of connectors (e.g., `Top: SteelWall, Bottom: SteelFloor, Left: Empty, Right: Empty`).
* **Entropy-Based Selection**:
  1. The algorithm identifies the cell in the generation bounds with the lowest Shannon entropy (fewest possible valid tiles remaining).
  2. It collapses this cell by selecting a tile configuration from its remaining possibilities weighted by local frequency rules.
  3. The collapse propagates to neighboring tiles, reducing their list of valid tiles based on adjacency rules.
* **Handling Contradictions**: If WFC encounters a contradiction (a cell with zero possible valid tiles), the algorithm backtracks up to $8$ steps. If backtracking fails to resolve the contradiction, it clears a $5 \times 5$ sub-grid centered on the failure and restarts that sub-grid with a fallback open-corridor tile.
* **Chunk Boundary stitching**: For structures spanning multiple chunks, the WFC engine reads the boundary tiles of adjacent, already generated chunks and uses their connection states as locked boundary constraints for the new collapse.

---

## 2. Biome Descriptions

The subterranean world of Drizzlet is divided into six distinct, vertically stacked and horizontally sprawling biomes.

| Biome Name | Primary Depth (Tiles) | Color Palette | Key Hazards | Key Resources |
| :--- | :--- | :--- | :--- | :--- |
| **1. Sunken Canopy** | $0 \text{ to } -500$ | Emerald, Moss Green, Pale Teal | Spore Clouds, Carnivorous Flora | Canopy Wood, Bioluminescent Sap |
| **2. Corrosive Shallows** | $-500 \text{ to } -1200$ | Lime Green, Bone White, Slate | Acid Pools, Corrosive Mist | Calcified Chitin, Reactive Crystals |
| **3. Bioluminescent Depths** | $-1200 \text{ to } -2500$ | Electric Indigo, Neon Violet | Pitch-Black Zones, Sonar Shock | Luminescent Fungi, Pressure Alloys |
| **4. Crystal Spirelands** | $-2500 \text{ to } -4000$ | Prismatic Cyan, Obsidian | Crystal Shards, Harmonic Resonance | Focus Crystals, Silicate |
| **5. Windswept Chasm** | $-4000 \text{ to } -6000$ | Dusty Ochre, Charcoal | Wind Shear, Falling Spires | Aero-Vein Ore, Windstones |
| **6. Steam Fissures** | $-6000+$ | Ash Black, Lava Orange | Magma Flows, Steam Vents | Obsidian, Geothermal Batteries |

---

### 2.1 Sunken Canopy

```
   \ \ \  _..---.._  / / /
    \ \  /   ___   \  / /     <- Glowing Canopy Ferns
     \  |   (o o)   |  /
======  \    \_/    /  ====== <- Hanging Vines (Inter-tile climbing chains)
         `--.._..--'
```

* **Aesthetic**: A massive underground humid rainforest. Giant, ancient decaying trunks support a dense, glowing fern canopy. Spore-drifting clouds refract light, creating volumetric god-rays from bioluminescent fungi.
* **Color Palette**:
  * Background: Deep Indigo `#0A0F1D`
  * Midground Flora: Emerald Green `#104F32`
  * Bioluminescence: Pale Teal `#64E9D2`
  * Soil/Trunks: Dark Bark Brown `#2C1A11`
* **Ambient Audio**: A dense layer of dripping water, low-frequency rustling of giant leaves, echoing clicks of insectoid life, and distant creaking of colossal branches under subterranean shifting.
* **Hazards**:
  * **Spore Clouds**: Triggered by disturbing spore-sacks; creates a gas cloud that impairs player vision and inflicts a coughing fit (drains stamina).
  * **Snapping Ferns**: Concealed bear-trap-like plants that snap shut when stepped on.
* **Resources**:
  * **Canopy Wood**: Flexible wood used for early-game climbing tools.
  * **Bioluminescent Sap**: Used for crafting long-lasting flare torches and sticky glow-paste.
* **Unique Physics**:
  * **Climbable Vines**: Procedural rope physics allow players to swing, climb, and anchor items to overhead vines.
  * **High Air Resistance**: Falling speeds are reduced by $25\%$ due to high air density and thick foliage.

---

### 2.2 Corrosive Shallows

```
  ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~
 [ Acid Pool: Viscous H2SO4 ]  <- Bubbling liquid surfaces
  \_________________________/
    ||   ||   ||   ||   ||     <- Calcified support pillars
```

* **Aesthetic**: A stark, hostile landscape of bleached-white calcified rock formations eroded by ancient chemical pools. Dense, low-hanging corrosive mists pool in depressions, illuminated from below by chemical reactions.
* **Color Palette**:
  * Liquids: Bubbling Acid Lime `#74F22C`
  * Rock Formations: Bone White `#E8E5D8`
  * Atmosphere/Mist: Sulfurous Yellow `#DFCD3B`
  * Background: Slate Gray `#1F2421`
* **Ambient Audio**: Constant chemical sizzling, hollow steam escaping from high-pressure vents, bubbling liquids, and the structural snapping of calcified pillars dissolving.
* **Hazards**:
  * **Acid Pools**: High-viscosity liquid pools that deal rapid corrosive damage to exposed skin and severely degrade metal armor durability.
  * **Corrosive Mist**: Fills low valleys; requires chemical respirators or causes slow, continuous health decay.
* **Resources**:
  * **Calcified Chitin**: High-density bone-like mineral used to craft acid-resistant armor plates.
  * **Reactive Crystals**: Highly volatile crystals used to craft explosive charges.
* **Unique Physics**:
  * **Liquid Viscosity**: Acid pools have a viscosity coefficient $\mu = 3.5 \times$ that of water, slowing movement speed but allowing players with specialized boots to slide or skim across the surface tension.
  * **Corrosive Degradation**: Tools made of raw iron or copper degrade $300\%$ faster in this biome unless coated with polymer sealant.

---

### 2.3 Bioluminescent Depths

```
      .::.
    .::::::.
   .::'  `::.   <- Pulsing Fungi Caps (Light Source)
   ::      ::
   `::.  .::'
     `::::'
     _|||_      <- Ethereal Spores (Drift upward against gravity)
```

* **Aesthetic**: An alien abyssal plain where light is entirely organic. Colossal neon mushroom forests and glowing tube anemones pulse in rhythmic waves, lighting up deep, cold underground lakes.
* **Color Palette**:
  * Fungi/Light: Electric Violet `#8B00FF`
  * Water/Glow: Neon Cyan `#00F0FF`
  * Shaded Rock: Deep Royal Purple `#120A2A`
  * Spores: Ethereal Pink `#FF6EC7`
* **Ambient Audio**: A low, oceanic sub-bass drone, rhythmic sonar-like pulses emitted by giant fungi, soft liquid movement, and the high-pitched calls of echo-locating creatures.
* **Hazards**:
  * **Pitch-Black Zones**: Areas where spores absorb all light. Flashlights and flares are rendered useless; players must rely on organic light sources.
  * **Sonic Disruption**: Certain anemones emit a shockwave if disturbed, temporarily deafening the player and disabling active HUD elements.
* **Resources**:
  * **Luminescent Fungi Spores**: Used to craft chemical cold-lights and night-vision elixirs.
  * **Pressure Alloys**: Rare heavy metals found in deep trenches, vital for crafting deep-diving pressure gear.
* **Unique Physics**:
  * **Sub-aquatic Buoyancy**: High atmospheric density allows players to leap higher and fall slower, mimicking underwater mechanics even out of water.
  * **Light Attenuation**: Light follows an exponential decay formula based on local spore density:
    $$I(d) = I_0 \cdot e^{-\alpha \cdot d}$$
    where $\alpha$ increases dramatically in dark zones.

---

### 2.4 Crystal Spirelands

```
       /\
      /  \
     / /\ \
    / /  \ \    <- Piezoelectric Spires (Resonate with sound)
   / /____\ \
  /__________\
```

* **Aesthetic**: A spectacular but dangerous cavern lined with massive, geometric crystal spires. Beams of light bounce off reflective walls, turning the cavern into a shifting kaleidoscope.
* **Color Palette**:
  * Crystal Highlights: Prismatic Cyan `#00FFFF`
  * Internal Glow: Magenta Sheen `#D90368`
  * Shadows: Obsidian Black `#03071E`
  * Ambient Refraction: Soft Lavender `#E0B1CB`
* **Ambient Audio**: A continuous high-frequency crystalline hum, musical chimes when spires touch, and sharp, gun-shot-like cracks of stress fractures propagating through the quartz structures.
* **Hazards**:
  * **Razor Shards**: Jagged crystal paths that cause the "Bleeding" debuff if crossed without reinforced footwear.
  * **Piezoelectric Discharges**: High-pressure geological shifts cause the spires to release static electric bolts toward conductive targets (like the player).
* **Resources**:
  * **Focus Crystals**: High-purity crystals used to focus lasers or construct advanced optical components.
  * **Silicate Powder**: Used in glass-blowing, electronics, and structural insulation.
* **Unique Physics**:
  * **Light Reflection**: Lasers, flashlight beams, and projectable lights reflect off crystal surfaces based on specular reflection rules:
    $$\theta_{\text{reflect}} = \theta_{\text{incidence}}$$
    Allowing players to solve mirror-redirection puzzles.
  * **Zero Friction**: Certain crystal slopes have zero friction ($\mu_k = 0.0$), converting all gravitational potential energy into kinetic energy without dampening.

---

### 2.5 Windswept Chasm

```
 ====\   /====
      \ |     <- Buffeting Air Currents (Force vectors)
      / | \
 ====/   \====
```

* **Aesthetic**: A terrifyingly deep vertical gorge. Raging updrafts howl through narrow stone arches. The player must navigate suspended bridges, collapsing scaffolds, and windworn rocky outcrops.
* **Color Palette**:
  * Rock Walls: Windworn Ochre `#C28430`
  * Sky/Chasm Core: Copper Orange `#D85A2B`
  * Dust Shroud: Sand Yellow `#E8CA82`
  * Shadow Depths: Charcoal Black `#1C1917`
* **Ambient Audio**: The deafening roar of wind, whistling air pressures, clattering ropes, creaking wood, and sudden rumbles of falling rock spires sheared by the gale.
* **Hazards**:
  * **Wind Shear**: Violent gusts that apply strong, directional horizontal forces, capable of throwing the player off platforms.
  * **Dust Storms**: Periodically sweep through, reducing vision to 2 tiles and draining stamina unless the player shelters behind solid blocks.
* **Resources**:
  * **Aero-Vein Ore**: Exceptionally lightweight metallic ore, used to craft antigravity components and lightweight armors.
  * **Windstones**: Shimmering crystals that naturally emit low gravity fields when current is applied.
* **Unique Physics**:
  * **Dynamic Drag and Lift**: Players equipped with gliders can fly using wind vectors. The lift force is calculated as:
    $$F_L = \frac{1}{2} C_L \cdot \rho \cdot v^2 \cdot A$$
    where wind velocity $v$ changes dynamically based on chasm width.
  * **Deflected Projectiles**: Throwing weapons, arrows, and physical projectiles are affected by wind force vectors, requiring players to aim against the wind.

---

### 2.6 Steam Fissures

```
     \  /  \  /
    __||____||__   <- High-Pressure Steam Pipes (Cracked)
   |  [STEAM]   |
~~/              \~~ <- Geothermal Magma flows
```

* **Aesthetic**: A hellish geothermal network. Massive basalt pipes and industrial vents burst, emitting superheated steam. Lava channels snake along the cavern floor, glowing with intense heat.
* **Color Palette**:
  * Hot Zones: Incandescent Orange-Red `#FF3F00`
  * Basalt Rock: Ash Gray `#242424`
  * Sulfur Vents: Sulfurous Yellow `#FAD02C`
  * Steam Clouds: White-Gray `#EAEAEA`
* **Ambient Audio**: Rhythmic jet-engine-like steam releases, deep tectonic groans, bubbling lava pools, and the screech of cooling metal.
* **Hazards**:
  * **Superheated Steam**: Jets of steam that deal massive damage and push players back with extreme force.
  * **Extreme Heat**: Requires active heat-sink cooling gear; otherwise, players suffer heatstroke, which slows movement and causes gradual health drain.
* **Resources**:
  * **Obsidian Glass**: Extremely sharp volcanic glass used to craft high-tier melee weapons.
  * **Geothermal Batteries**: Heat-absorbing cores charged near vents, used to power base machinery.
* **Unique Physics**:
  * **Thermal Updrafts**: Vents create high-velocity vertical columns. Entering them launches the player upward, acting as jump pads.
  * **Thermal Conduction**: Metal blocks conduct heat. Standing on metal tiles adjacent to lava channels will burn the player even without direct lava contact.

---

## 3. Environmental Hazards

Drizzlet features a dynamic hazard system that operates on both local cellular levels and macro-cycle timelines.

```mermaid
graph TD
    A[Cycle Timer Starts] --> B[Seismic Hums / Vibrations]
    B --> C[Atmospheric Color Shift]
    C --> D[Condensation & Barometric Drop]
    D --> E[Flash Flood / Pressure Crush Begins]
    E --> F[Terminal Storm: Death to Exposed Entities]
    F --> G[Cycle Reset / Sleep State Check]
```

### 3.1 Acid Rain
Exclusively occurring in upper subterranean zones open to the toxic atmosphere.
* **Atmospheric Degradation**: Acid rain drops are simulated as particle entities that react with blocks. When a droplet hits a block, it checks the block's acid-resistance coefficient ($R_a$):
  * $R_a = 0.0$ (Wood, Soil): Block degrades to an empty tile after $10$ seconds of rain contact.
  * $R_a = 0.5$ (Unprotected Iron/Stone): Block slowly turns into a weathered, cracked variant, reducing its mining resistance.
  * $R_a = 1.0$ (Glass, Calcified Chitin, Gold): Immune.
* **Player Corrosion**: Dealt as health decay bypasses standard shields unless the player is equipped with rubberized or chitinous outer layers.

### 3.2 Tectonic Shifts
Triggered by macro-environmental events or deep drilling.
* **Seismic Waves**: The screen shakes violently, adding a noise vector to player input.
* **Cave-ins**: Solid blocks (gravel, basalt dust, loose soil) above the player convert into physical, gravity-affected falling entities. If a falling block collides with a player, it inflicts blunt force trauma:
  $$Damage = \text{Mass} \cdot \text{FallVelocity}$$
* **Pathfinding Invalidation**: Tectonic shifts recalculate the local navigational A* mesh, forcing AI creatures to adapt to newly blocked or opened passages.

### 3.3 Wind Shear
Calculated in the Windswept Chasm using a 2D wind vector field $\vec{W}(x, y)$.
* **Aerodynamic Forces**: Applied to any non-anchored physics body:
  $$\vec{F}_{\text{wind}} = \frac{1}{2} C_d \cdot A \cdot \rho \cdot (\vec{V}_{\text{wind}} - \vec{V}_{\text{body}})^2$$
* **Platforming Disruption**: When running along narrow ledges, sudden wind shear spikes force players to counter-steer or use magnetic grappling hooks to anchor themselves.

### 3.4 Toxic Gas Pockets
Gas dispersion uses a cellular automata model similar to fluid dynamics.
* **Gas Properties**: Each gas tile holds a concentration value ($C \in [0, 1]$) and a density variable relative to air.
  * **Light Gases (e.g., Methane)**: Diffuse upward, pooling along cavern ceilings.
  * **Heavy Gases (e.g., Carbon Monoxide, Hydrogen Sulfide)**: Sink, pooling in valleys and pits.
* **Dispersion Rules**: At each tick, gas flows to empty neighboring tiles based on concentration gradients:
  $$C_{\text{new}} = C_{\text{old}} + D \cdot \nabla^2 C$$
* **Ignition**: If a gas pocket with high Methane concentration comes into contact with an open flame (torch, flare, or gun spark), it triggers a thermal explosion, destroying fragile blocks and burning nearby entities.

### 3.5 Cycle-Based Pressure Storms
Similar to the rain cycles in *Rain World*, Drizzlet's world is governed by a cyclic pressure storm system caused by planetary compaction.

#### Cycle Phases
1. **Calm Phase (Duration: 12-18 minutes)**: Safe exploration. Light precipitation, ambient lighting is stable.
2. **Warning Phase (Duration: 2 minutes)**:
   * Earth-shaking seismic hums rattle screens.
   * Ambient light dims to a muddy brown/indigo hue.
   * Water droplets start forming along all background walls (condensation warning).
3. **Crush Phase (Duration: 1 minute)**:
   * Barometric pressure rises exponentially.
   * Player stamina regeneration drops by $50\%$ due to oxygen displacement.
   * Subterranean channels begin to flood with high-pressure water/slurry.
4. **Terminal Storm Phase (Lethal)**:
   * Massive torrents of water flood all non-sealed caverns.
   * Pressure forces crush any player exposed to the open environment, dealing $100$ damage per second.
   * Only sealed bunkers (Shelters) protect against death.

#### Shelter Mechanics
* **Discovery**: Shelters are ancient, reinforced iron hatches scattered throughout biomes.
* **Lockdown**: Once inside, the player activates the manual hydraulic lock. The vault door seals, isolating the room from the world system.
* **Cycle Resolution**: The game state is saved (world state, inventory, unlocked biomes). The simulation ticks forward, resetting the pressure storm timer. The doors open to a freshly drained world, starting the next cycle.

---

## 4. Level Streaming and Chunk-Based Loading Systems

To support an infinite 2D world on Pygame without memory exhaustion or CPU latency, Drizzlet utilizes a multi-threaded chunk-based streaming architecture.

```mermaid
graph LR
    A[Player Coordinates] --> B[Determine Active Grid]
    B --> C[Active Area: Load & Simulate]
    B --> D[Buffer Area: Load Only]
    B --> E[Unload / Serialize Out-of-Range Chunks]
    C --> F[Frame Render & Physics]
```

### 4.1 Chunk Architecture
The world is split into a grid of independent, addressable **Chunks**.
* **Dimensions**: $32 \times 32$ tiles.
* **Data Payload**: Each chunk is represented as a structured object containing:
  ```python
  class Chunk:
      def __init__(self, cx, cy):
          self.cx = cx
          self.cy = cy
          self.tiles = numpy.zeros((32, 32), dtype=numpy.uint16)  # Tile ID array
          self.decorations = []                                   # Flora, background objects
          self.entities = []                                      # Active mobs, items on ground
          self.gas_grid = numpy.zeros((32, 32), dtype=numpy.float32)# Gas concentration
          self.light_grid = numpy.zeros((32, 32), dtype=numpy.uint8)# Light value overlay
          self.is_dirty = False                                   # Needs disk serialization
          self.is_generated = False                               # Generation complete flag
  ```

### 4.2 Coordinate Mapping
Global screen or world coordinates $(x, y)$ in pixels are converted to tile and chunk coordinates via fast bit-shifting:
* **Tile Size**: $16 \times 16$ pixels (shift factor: 4).
* **Chunk Size**: $32 \times 32$ tiles (shift factor: 5).

$$\text{Tile}_x = x \gg 4, \quad \text{Tile}_y = y \gg 4$$
$$C_x = \text{Tile}_x \gg 5, \quad C_y = \text{Tile}_y \gg 5$$
$$\text{LocalTile}_x = \text{Tile}_x \& 31, \quad \text{LocalTile}_y = \text{Tile}_y \& 31$$

### 4.3 Streaming Ring-Buffer (Active Area)
The streaming engine keeps a concentric ring of chunks loaded relative to the player's current chunk coordinates $(P_{Cx}, P_{Cy})$.

```
  +---+---+---+---+---+
  | U | U | U | U | U |   U = Unloaded (Serialized to disk)
  +---+---+---+---+---+
  | U | L | L | L | U |   L = Loaded, Physics & AI asleep (Buffer Zone)
  +---+---+---+---+---+
  | U | L | A | L | U |   A = Active Zone (Full simulation, rendering)
  +---+---+---+---+---+
  | U | L | L | L | U |
  +---+---+---+---+---+
  | U | U | U | U | U |
  +---+---+---+---+---+
```

* **Active Zone (Radius: 2 Chunks)**:
  * Fully loaded, rendered, and ticked.
  * Rigidbody physics, collision resolution, AI state machines, and gas dispersion are fully simulated.
* **Buffer Zone (Radius: 3 Chunks)**:
  * Loaded into memory, but inactive.
  * Entities are stored in a serialized state and do not tick or move.
  * Used to ensure smooth transitions when the player crosses chunk boundaries.
* **Unload Zone (Radius > 3 Chunks)**:
  * Chunks are serialized, checked for modifications (`is_dirty`), written to disk if necessary, and garbage collected.

### 4.4 Threaded Level Streaming Pipeline
Loading or generating chunks on the main thread causes stuttering (micro-freezes) due to disk I/O and complex noise calculations. Drizzlet solves this using an asynchronous worker thread pool.

* **World Streamer Daemon**: A dedicated background thread handles chunk I/O.
* **The Queue System**:
  * `LoadQueue`: Priority queue of chunk coordinates that need loading or generation, sorted by proximity to the player.
  * `SaveQueue`: FIFO queue of modified chunk objects waiting to be written to disk.
  * `StitchQueue`: Thread-safe queue containing loaded chunks ready to be integrated into the main active world map during the next frame tick.

#### Loading / Generating Lifecycle
1. When the player enters a new chunk, the system calculates the required chunk coordinates.
2. If a coordinate is not in memory, it is pushed to the `LoadQueue`.
3. The background worker threads pop coordinates:
   * **Case A: Disk Cache Hits**: If `/world/chunks/chunk_{cx}_{cy}.dat` exists, read and unpack the serialized chunk data.
   * **Case B: Disk Cache Misses**: Run the generation pipeline (Simplex Noise $\rightarrow$ Cellular Automata Cave Smoothing $\rightarrow$ Decorator placement).
4. The generated/loaded chunk is pushed to the `StitchQueue`.
5. At the start of the next physics update, the main thread pops up to 2 chunks from the `StitchQueue` and integrates them into the active game state. This limits the "stitching cost" per frame to keep frame rates above 60 FPS.

### 4.5 Serialization and Memory Management
To minimize disk footprints and load times, Drizzlet utilizes binary serialization:
* **Compression**: Run-Length Encoding (RLE) is applied to the `tiles` array, as subterranean chunks contain long sequences of identical tile IDs (e.g., solid basalt rock).
* **Disk Format**: Chunks are saved under `/world/chunks/` using a custom compressed binary structure:
  * `Header (12 bytes)`: Magic bytes `DRZLT`, Chunk $C_x$ (4 bytes), Chunk $C_y$ (4 bytes).
  * `Tile Data (Variable Size)`: RLE compressed tile payload.
  * `Entity Data (Variable Size)`: JSON-serialized list of non-static entities.
* **Memory Limits**: The game maintains a maximum pool of 49 loaded chunks. Once the pool exceeds this limit, chunks furthest from the player are discarded, with dirty chunks serialized before disposal.

---

> [!IMPORTANT]
> All systems described in this document must align with Pygame's single-threaded rendering constraint. The threading pipeline must strictly avoid calling Pygame surface drawing methods on worker threads; all visual assets must be loaded and converted to Pygame surfaces on the main thread during the stitching phase.

> [!TIP]
> To optimize NumPy performance during noise calculations and cellular automata loops, it is recommended to run heavy array operations using vectorized NumPy methods or compile them using Pythran/Numba to bypass the Python Global Interpreter Lock (GIL).
