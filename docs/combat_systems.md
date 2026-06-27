# Drizzlet: Combat, Interactables, and Survival Systems Design Document
**Document Reference:** DD-CSS-001  
**Status:** DRAFT (System Specifications)  
**Target Architecture:** Unity / custom 2D Physics Engine (Fixed-update cycle, ECS/OOP hybrid)

---

## 1. Executive Summary & Design Philosophy
*Drizzlet* is a systemic 2D survival action-platformer set in a hyper-reactive, rain-drenched ecosystem. The game emphasizes emergent, physics-driven interactions, ecological simulation, and punishing cyclical survival loops. 

### Core Design Pillars
1. **Physical Materiality:** Every entity, item, and hazard occupies a rigid body state. Combat is not calculated via abstract hitboxes and static damage values; it is determined by kinetic energy, surface friction, angle of attack, and soft-body deformation.
2. **Ecological Coherence:** Creatures behave according to biological needs (hunger, fear, territoriality, weather avoidance). The player is not the center of the universe, but another organism occupying a mid-tier niche in the food web.
3. **Sensory-Driven Gameplay:** Information is conveyed through dielectric cues—audio cues, light emissions, character animation postures, and screen-space weather effects—rather than traditional HUD overlays.

---

## 2. Physics-Based Combat & Physiology

```mermaid
flowchart TD
    A[Throw Input] --> B[Calculate Throw Velocity & Mass]
    B --> C[RigidBody2D Trajectory Simulation]
    C --> D{Collision Event}
    D -->|Impact Angle & Velocity| E[Calculate Penetration Depth]
    D -->|Friction & Angle| F[Deflect / Bounce]
    E --> G[Apply Kinetic Damage]
    E --> H[Instantiate DistanceJoint2D Pin]
```

### 2.1 Physics-Based Combat & Throwing
All projectiles and physical strikes utilize rigid-body simulation. Damage is computed dynamically at the point of contact.

#### Mathematical Foundation of Damage & Penetration
Let $m_p$ be the mass of the projectile, $\vec{v}_p$ be the velocity vector at the moment of impact, and $\vec{v}_t$ be the velocity vector of the target.
The relative velocity vector is:
$$\vec{v}_{rel} = \vec{v}_p - \vec{v}_t$$

The kinetic energy ($E_k$) available at impact is:
$$E_k = \frac{1}{2} m_p \|\vec{v}_{rel}\|^2$$

The effective penetration energy ($E_{pen}$) depends on the impact angle $\theta$ (the angle between the projectile's forward vector and the surface normal of the collision point):
$$E_{pen} = E_k \cdot \cos(\theta)$$

Whether a projectile deflects or penetrates is determined by the target's armor thickness ($T_a$) and structural integrity coefficient ($\mu_s$):
$$\text{If } E_{pen} < T_a \cdot \mu_s \implies \text{Deflection (Elastic Collision)}$$
$$\text{If } E_{pen} \ge T_a \cdot \mu_s \implies \text{Penetration (Inelastic Collision & Joint Binding)}$$

In the case of deflection, a standard elastic bounce is calculated with a restitution coefficient $e$ based on material properties:
$$\vec{v}'_{rel} = \vec{v}_{rel} - (1 + e)(\vec{v}_{rel} \cdot \hat{n})\hat{n}$$

In the case of penetration, the projectile embeds itself into the target body. A `DistanceJoint2D` is dynamically created between the projectile's `Rigidbody2D` and the hit bone of the target's ragdoll system, transfering $100\%$ of momentum and causing a physical drag penalty.

#### Throwing Mechanics & Momentum Transfer
Throwing is influenced by player momentum, wind velocity ($\vec{w}$), and fluid resistance (rain density/air drag).
The final launch velocity ($\vec{v}_{launch}$) of a thrown object is:
$$\vec{v}_{launch} = \vec{v}_{base\_throw} + \alpha \cdot \vec{v}_{player}$$
Where $\alpha \in [0.5, 1.2]$ is the momentum transfer coefficient, varying based on player movement states (running, sliding, or jumping).

*   **Slide Throw (Boosted):** Sliding transfers maximum forward momentum ($\alpha = 1.2$), aligning the throw vector close to the ground plane, enabling high-velocity, low-profile attacks.
*   **Aerial Throw:** Throwing mid-air applies an equal and opposite force to the player, causing minor recoil that can be used to tweak aerial trajectories.

---

### 2.2 Biting & Latching Mechanics
Predator-prey interactions and player melee attacks rely on the **Latching System**. Instead of a static attack animation, a bite triggers a physical grab.

#### Bite Logic and Joints
When a bite hitbox (typically a mouth sensor attached to a skeletal joint) intersects with a target's collider and the input trigger is held:
1. A collision check identifies the specific bone/sprite boundary.
2. A `HingeJoint2D` or `SpringJoint2D` is instantiated at the contact point.
3. The biter's mass is added to the victim's local load, dragging down their speed and jumping capability.

#### Tear Mechanics & Escape
To break a latch, the victim must execute rapid directional inputs (wiggly movements) or strike the attacker. 
*   **Wiggle Force:** Each rapid input reversal generates an impulse force:
    $$F_{escape} = \sum (I_{input} \cdot f_{frequency})$$
*   If $F_{escape} > \text{Bite Force Threshold} (F_{bite})$, the joint breaks, causing a minor tear damage:
    $$D_{tear} = \beta \cdot F_{bite}$$
*   **Bite Tear (Attacker Initiated):** The attacker can pull back physically. If the distance between the attacker's center of mass and the bite joint exceeds the maximum joint limits, the joint is deleted and a chunk of flesh is harvested (applied as food/calories to the attacker, leaving a wound on the victim).

---

### 2.3 Status Effects
Status effects are simulated over time ($t$) and directly alter physics variables, movement parameters, and AI state machines.

| Status Effect | Primary Vector | Physics & Behavioral Alterations | Mitigation / Cure |
| :--- | :--- | :--- | :--- |
| **Poison** | Venom glands, toxic spores | Stamina regeneration rate reduced by $75\%$. Random muscle spasms (spurious micro-impulses applied to ragdoll joints). | Neutralizing herbs, clean water immersion. |
| **Stun** | Heavy impacts, electric shocks | Rigid body state switches to `Ragdoll` (disables motor forces). Gravity scale increases by $15\%$ (simulating limp weight). | Time-based decay; impacted by kinetic mass. |
| **Acid** | Corrosive flora, acid spit | Linear decay of armor thickness $T_a$: $\frac{dT_a}{dt} = -K_{acid}$. Increases collision friction coefficient $\mu_f$. | Water washing, alkaline mud. |
| **Burn** | Fire hazards, hot steam | Direct depletion of Moisture/Hydration meter. AI enters `Panic` state (random pathfinding). | Rain exposure, water body diving. |

#### Mathematical Recovery Curves
The recovery from **Stun** is determined by the entity’s constitution factor ($C_y$) and the magnitude of the stun force ($F_{stun}$):
$$\tau_{stun\_duration} = \frac{F_{stun}}{C_y \cdot M_{body}}$$

The recovery from **Poison** concentration ($P_c$) over time is modeled using exponential decay, unless aggravated by high activity:
$$P_c(t) = P_c(0) \cdot e^{-\gamma \cdot t} \cdot (1 + \mu_{exertion})$$
where $\mu_{exertion}$ is proportional to the player's current rate of calorie expenditure.

---

### 2.4 Defensive Adaptations (Fauna & Player)
Creatures adapt to the harsh environment using specialized physical structures:

```
          [Camouflage] -> Blends Sprite Alpha / Lowers AI Sensory Radius
               |
  Physical -> [Shells]     -> Deflects Projectiles (Adds Impulse Recoil)
  Defenses     |
              [Quills]     -> Retaliatory Puncture Damage & Pinning
```

1. **Camouflage:**
   *   **Static Blending:** Modulates the sprite rendering shader to interpolate between the creature's default texture and the average color of the overlapping background tiles.
   *   **Dynamic Detection:** The AI detection radius ($R_{detect}$) for a camouflaged entity is scaled by velocity ($v$) and lighting intensity ($L$):
       $$R_{detect} = R_{base} \cdot \left( \delta_{cam} + (1 - \delta_{cam}) \cdot \frac{v}{v_{max}} \right) \cdot \frac{L}{L_{max}}$$
       Where $\delta_{cam} \approx 0.15$ is the camouflage efficiency.

2. **Shells:**
   *   **Directional Shielding:** Colliders are mapped to different tags. The shell collider has high structural integrity ($T_a \to \infty$, $\mu_s \to \infty$).
   *   **Impact Rebound:** Direct hits on the shell transfer an opposite elastic impulse back to the projectile, neutralizing damage.
   *   **Retraction State:** When threatened, the creature retracts its soft tissue colliders inside the shell bounds, disabling movement but reducing vulnerable hitbox area to $0\%$.

3. **Quills:**
   *   **Melee Contact Return:** Any physical contact with a quill-covered surface (velocity threshold $v_{impact} > 1.5 \text{ m/s}$) triggers a puncture calculation. Quills break off and embed in the attacker.
   *   **Quill Ejection (Active Defence):** The creature can contract muscle layers to rapidly eject a pressurized array of quills in a radial or directional arc. Quills act as low-mass, high-velocity spears that inflict minor damage but high stun.

---

## 3. Interactable Items

```
              ┌───────────────┐
              │  Equip Slot   │
              └───────┬───────┘
                      │
        ┌─────────────┼─────────────┐
        ▼             ▼             ▼
   [Spears]     [Vines/Ropes]  [Consumables]
   - Bone       - Grappling    - Spore Bombs
   - Spore      - Swinger      - Shield Fruit
   - Electric                  - Echo Locators
```

### 3.1 Spears (Tactical Projectiles & Melee Tools)
Spears are the primary offensive and utility tools. They are carried in hands or strapped to the back slot.

*   **Bone Spear:**
    *   *Mass:* $1.2 \text{ kg}$
    *   *Base Damage:* $1.0 \text{ HP}$ (Standard predator has $4.0 - 8.0 \text{ HP}$)
    *   *Behavior:* Standard projectile. Can be retrieved from walls or corpses.
    *   *Utility:* Can be thrown into soft terrain (mud, organic growth) to act as a temporary platform for climbing.
*   **Spore Spear:**
    *   *Mass:* $1.5 \text{ kg}$
    *   *Base Damage:* $0.5 \text{ HP}$ direct + gas release.
    *   *Behavior:* Explodes on impact, creating a $2.5\text{m}$ radius cloud of toxic spores (lasts $8 \text{ seconds}$).
    *   *Trigger:* Mechanical pressure plate on the tip triggers a chemical chamber compression.
*   **Electric Spear:**
    *   *Mass:* $1.8 \text{ kg}$
    *   *Base Damage:* $0.8 \text{ HP}$ direct + electric shock.
    *   *Behavior:* Releases a high-voltage current on impact. Stuns the target for $3.0 \text{ seconds}$ and chains to adjacent wet targets (wetness modifier checked on surrounding entities).
    *   *Recharging:* Must be exposed to active storm rain or hit by lightning to regain charge.

---

### 3.2 Grappling Vines
An organic traversal item that utilizes rope-chain physics.

#### Physics & Joint Chain Specs
A Grappling Vine consists of a series of $N$ linked rigid bodies connected by `DistanceJoint2D` components.
*   **Raycast Targeting:** Pressing the grapple button casts a sensory path along the aim vector.
*   **Attachment Point:** Connects only to organic surfaces (moss-covered ceilings, tree branches, soft soil). Non-anchoring surfaces (hard stone, metal plates, smooth shell plates) cause the hook to slide off.
*   **Verlet Integration (Visual & Physics Approximation):** For loose hanging vines, a custom Verlet integration loop simulates wind sway and collision:
    $$\vec{x}_i(t + dt) = \vec{x}_i(t) + \alpha (\vec{x}_i(t) - \vec{x}_i(t - dt)) + \vec{a} \cdot dt^2$$
    Where $\alpha$ is a damping coefficient ($0.99$) and $\vec{a}$ is gravity combined with wind forces.
*   **Climbing & Tension:** The player can adjust the length of the joint chain using movement inputs. Shortening the rope pulls the player up, storing elastic potential energy that can be converted into launch velocity upon release.

---

### 3.3 Spore Bombs
Consumable defensive throwables harvested from gas-releasing mushrooms.

*   **Impact Dispersion:** Upon impact, the capsule ruptures, spawning a particle system with standard circular colliders representing gas packets.
*   **AI Pathfinding Interruption:** The gas packets block AI vision raycasts. Predators entering the cloud lose sight of the target, drop aggro, and execute a choking animation (disabling attacks for $2.5 \text{ seconds}$).
*   **Flammability:** Spores act as aerosolized fuel. If exposed to a spark, burn effect, or electric spear charge, the cloud ignites, causing a localized explosion:
    $$D_{explosion} = D_{base} \cdot \left(1 - \frac{dist}{Radius}\right) + \text{Apply Burn Effect}$$

---

### 3.4 Shield Fruits
A dense, multi-layered fruit that can be held or consumed.

*   **Defensive Utility:** When held in the off-hand, the Shield Fruit automatically positions itself to intercept incoming projectiles based on character orientation.
*   **Durability Metric:** The fruit shell has $3.0 \text{ HP}$ structural health. It blocks all physical damage and absorbs acid spit (reducing durability by $1.0$ per hit).
*   **Consumption:** If eaten while the shell is intact, it restores $2$ Calorie units. If the shell is broken by attacks, the soft, nutritious interior is exposed, restoring $4$ Calorie units but rendering it useless as a shield.

---

### 3.5 Light-Emitting Pods
Bioluminescent seed pods found in deep cave systems.

*   **2D Dynamic Lighting Engine integration:** Incorporates a point-light source component.
*   **Stats:**
    *   *Luminosity:* $15 \text{ lux}$ at core, decaying radially: $I(r) = I_0 / r^2$.
    *   *Lifespan:* Indefinite when dry. Once exposed to heavy rain, the bioluminescent chemical dissolves over $120 \text{ seconds}$.
*   **Fauna Behavior Modification:**
    *   *Photophobia:* Cave-dwelling predators (e.g., Blind Stalkers) will actively retreat from the light radius.
    *   *Phototaxis:* Small flying insects and surface prey are attracted to the light source, allowing the player to set up traps.

---

### 3.6 Echo Locators
Carved fungal growths that emit high-frequency acoustic waves.

*   **Active Sonar Mapping:** Emits a fast-expanding ring collider that checks for terrain intersections. The physics engine renders a temporary outlines overlay on all surfaces, allowing navigation in pitch-black underground biomes.
*   **Frequency Modulation (Tuning):** The locator can be tuned to three frequency states:
    *   *Low Frequency:* Long range, reveals major structural geometry. Attracts giant leviathans.
    *   *Medium Frequency:* Standard mapping. Neutral.
    *   *High Frequency:* Short range, reveals moving entities (predator outlines through walls). Disorients echolocating predators (e.g., Bat-Snakes), inducing temporary stun and erratic movement.

---

## 4. Flora Interactions (Ecological Hazards & Aids)

```
        ┌────────────────────────────────────────────────────────┐
        │                 FLORA INTERACTIONS                     │
        └──────────────────────────┬─────────────────────────────┘
                                   │
         ┌─────────────────┬───────┴─────────┬──────────────────┐
         ▼                 ▼                 ▼                  ▼
   [Carnivorous]      [Gas Fungi]      [Spore-Pads]       [Toxic Vines]
   - Maw-Ferns        - Puff-Caps      - Spring-Moss      - Whiplash
   - Snap-Grasps      - Spore Clouds   - Restoration      - Thorny
```

### 4.1 Carnivorous Plants (Maw-Ferns & Snap-Grasps)
Plants that mimic safe terrain but trap passing organisms.

*   **Trigger Mechanics:** Uses a multi-stage detection process.
    1. *Stalk Sensor:* A trigger zone detects entry of entities with mass $M > 0.5 \text{ kg}$.
    2. *Snap Threshold:* If the entity remains stationary or moves below a threshold speed ($v < 0.2 \text{ m/s}$) for $0.8 \text{ seconds}$, the plant triggers.
*   **Physics Trapping:** The plant model switches from a passive animation state to a rigid physics trap. The leaves/jaws close, wrapping the target in a confined container collider.
*   **Escape Window:**
    *   A constant crushing force is applied to the trapped entity.
    *   The player must struggle (generating $F_{escape}$) or slash the container from inside using a knife or spear.
    *   Digestion Rate: Deals $0.2 \text{ HP}$ acid damage per second to the trapped entity.

---

### 4.2 Gas-Releasing Mushrooms (Puff-Caps)
Fungal growths that release volatile substances when physically disturbed.

*   **Vibration Triggering:** Utilizes a sensory system linked to physics impulses. If a collision occurs with an impulse $J > 2.0 \text{ Ns}$ (e.g., player landing from a high fall, a spear impact, or a heavy creature running over it), the mushroom compresses and ruptures.
*   **Fluid-Dynamical Simulation:** The gas cloud expansion is calculated using a cell-based cellular automata model:
    $$G_{density}(x, y, t+1) = G_{density}(x, y, t) + D \cdot \nabla^2 G_{density} - \text{RainWash}(R)$$
    Where $D$ is the diffusion coefficient, and $\text{RainWash}(R)$ is a subtraction term proportional to the current rain intensity $R$. Heavy rain washes away gas clouds rapidly, while closed caves allow them to linger.

---

### 4.3 Bouncy Spore-Pads (Spring-Moss)
Elastic biological structures that assist traversal.

*   **Coefficient of Restitution ($e$):** Spring-Moss possesses an extreme restitution coefficient of $e = 1.35$ (normal surfaces have $e \in [0.1, 0.4]$).
*   **Kinetic energy multiplication:** The pad compressively stores incoming kinetic energy and releases it with additional muscle-like spring contraction, accelerating the player upwards:
    $$v_{out} = -e \cdot v_{in} + v_{spring}$$
*   **Fall Damage Absorption:** Landing on Spring-Moss overrides the standard fall-damage calculation. Instead of applying structural stress damage to the player's skeletal joints, the fall energy is fully absorbed by the plant, storing it for a major jump boost.

---

### 4.4 Toxic Vines (Bramble-Whiplash)
Hanging vines that reacts to rapid movements.

*   **Tension Trigger:** Passing through a Bramble-Whiplash zone slowly ($v < 1.0 \text{ m/s}$) allows the vine to slide harmlessly over the body. Exceeding this speed threshold snags the vine.
*   **Retaliatory Strike:** Snagging triggers an elastic snap-back. The vine behaves as a spring joint under tension, whipping back toward its origin point and dragging sharp thorns across the player.
*   **Debuff Delivery:** Inflicts puncture damage and applies the **Poison** status effect. Can be cleared out of pathways permanently by burning them or severing them with specialized bladed tools.

---

## 5. Survival and Cycle Systems

Survival in *Drizzlet* is governed by cyclic weather events. Players must balance metabolic needs, progress their attunement, and secure shelter before the rain cycle ends and floods the ecosystem.

```
                      [START CYCLE]
                            │
                            ▼
                    Active Exploration
              (Manage Calories & Hydration)
                            │
            ┌───────────────┴───────────────┐
            ▼                               ▼
       [Find Shelter]              [Caught in Storm]
     Requires Calories                   Rain Level Rises
            │                               │
    ┌───────┴───────┐                       ▼
    ▼               ▼                  Death / Drown
[Hibernate]    [Attune]                     │
(Save Game)  (Progression)                  ▼
    │               │               Attunement Lost
    └───────┬───────┘
            ▼
       [NEXT CYCLE]
```

### 5.1 Calorie & Energy Metabolism
The player's physiological state is governed by two key parameters: **Calories** (macronutrient storage) and **Hydration** (moisture level).

#### Metabolic System Design (Data Structures)
```python
class MetabolicSystem:
    def __init__(self):
        self.max_calories = 100.0
        self.current_calories = 50.0
        self.hibernation_threshold = 70.0
        
        self.hydration = 100.0  # Crucial for moisture-dependent Drizzlet
        self.max_hydration = 100.0
        
        # Basal Metabolic Rate (BMR) - constant draw
        self.bmr_rate = 0.05  # per second
        
        # Active metabolic expenditure coefficients
        self.exertion_states = {
            "idle": 1.0,
            "running": 1.8,
            "climbing": 2.5,
            "swimming": 3.0,
            "carrying_heavy": 3.5,
            "shivering": 2.0  # Caused by hypothermia / rain-chill
        }

    def update_metabolism(self, dt, current_state, ambient_temperature, is_wet):
        # Calculate exertion cost
        multiplier = self.exertion_states.get(current_state, 1.0)
        
        # Apply temperature modifications (shivering increases calorie burn)
        if ambient_temperature < 10.0 and not is_wet:
            multiplier *= self.exertion_states["shivering"]
        elif ambient_temperature < 5.0 and is_wet:
            # Extreme hypothermia
            multiplier *= (self.exertion_states["shivering"] * 2.0)
            
        # Drain Calories
        self.current_calories -= self.bmr_rate * multiplier * dt
        self.current_calories = max(0.0, self.current_calories)
        
        # Hydration dynamics (Drizzlet must stay moist)
        if not is_wet:
            self.hydration -= 0.1 * dt  # Dehydration in dry regions
        else:
            self.hydration += 0.5 * dt  # Rapid rehydration in water/rain
        self.hydration = min(self.max_hydration, max(0.0, self.hydration))
        
        # Apply starvation effects
        if self.current_calories <= 0.0:
            self.apply_starvation_debuffs()
```

#### Starvation State Mechanics
When Calories reach $0$:
*   **Physical Weakness:** Throwing velocity scale $\alpha$ is reduced by $50\%$.
*   **Motor Impairment:** Stamina capacity is halved. Visual camera shake simulates dizziness.
*   **Health Decay:** If the player is in starvation state and continues to sprint or jump, they take direct damage to health:
    $$\frac{dHP}{dt} = -0.05 \cdot \text{Movement Velocity Magnitude}$$

---

### 5.2 Shelters & Hibernation
Shelters are sealed, reinforced structural chambers scattered throughout the biomes. They serve as the only checkpoints to save game progress.

*   **Shelter Sealing Protocol:**
    1. The player enters the shelter chamber.
    2. The mechanical lever is activated.
    3. Heavy hydraulic doors slide shut, isolating the inner room. The chamber's `Rigidbody2D` grid isolates it from the global water rise and predator pathfinding grids.
*   **Hibernation Requirements:**
    *   To hibernate successfully and progress to the next cycle, the player must possess calories above the `hibernation_threshold` (e.g., $70/100$, represented visually as 7 filled food pips).
*   **Starvation Hibernation (Desperation Save):**
    *   If the player attempts to hibernate with calories below the threshold, the shelter enters a **Starved Cycle**.
    *   The game is saved, but the player begins the next cycle with $0$ calories, permanent physical weakness debuffs, and a frozen attunement progression. The player must find food within $180 \text{ seconds}$ of the next cycle or perish.

---

### 5.3 Attunement Progression (Elemental Harmony / Karma)
Attunement represents the player's biological harmony with the cycling elements of Drizzlet. It is symbolized by a series of runic glyphs that rise and fall.

```
       [Glyph V] Attuned - Master of Migration (Access to high-tier gates)
          ▲
          │ (Hibernate with food / Success)
       [Glyph IV] Alert
          ▲
          │
       [Glyph III] Sustained
          ▲
          │
       [Glyph II] Aware
          ▲
          │
       [Glyph I] Basic Survival (Starting Tier)
```

#### Attunement Mechanics
*   **Tiers:** 5 tiers of Attunement.
*   **Increase Condition:** Successfully completing a cycle by hibernating with sufficient food increases Attunement by $1$ tier.
*   **Decrease Condition:** Dying in the wild resets the cycle and reduces Attunement by $1$ tier.
*   **Attunement Gates:** Heavy pneumatic gates isolate different regions of the map. These gates feature ancient scanning arrays that read the player's attunement glyph. If the player's current tier is lower than the gate's requirement, the gate remains closed, preventing progression to harder biomes.

#### Attunement Flowers (Karma Protectors)
*   If the player consumes an **Attunement Flower** (a rare bioluminescent flora that grows where the player last died), their attunement is shielded.
*   Upon their next death, the attunement level does not decrease, and the protective shield breaks.

---

### 5.4 Cycle & Seasonal Migrations
The passage of time in Drizzlet is tracked in **Cycles** (representing one diurnal period, culminating in a devastating storm) and **Seasons** (groups of 15-20 cycles).

#### The Rain Cycle Timeline
A standard cycle lasts $600 \text{ seconds}$ (10 minutes) of active gameplay.

```
000s ──────────────────────── 480s ────────────── 540s ────────────── 600s ─────────> Time
[Cycle Start]             [Rain Warning]       [Heavy Drizzle]     [Torrential Flood]
Calm weather              Sirens / Lighting    Speed -20%          Drowning Damage
Prey abundant             Prey flee            Water level rises   Instadeath outside
```

1. **Active Exploration (0s – 480s):** Weather is clear or mild drizzle. Normal predator spawning.
2. **Rain Warning (480s – 540s):** Screen shakes, sky color shifts to deep charcoal, and screen-space water droplet particles intensify. Ambient audio transitions to roaring wind and thunder. Predators abandon search-and-destroy AI states and run toward their respective dens.
3. **Heavy Drizzle (540s – 600s):** Heavy rainfall applies a constant downward force vector to all non-anchored entities. Water tiles begin rising from the bottom of the map at a rate of $0.5 \text{ meters/second}$. Player movement speed is reduced by $20\%$ due to wet friction and heavy air.
4. **Torrential Flood (600s+):** The map is fully submerged. Non-sheltered entities are subjected to crushing water currents and take $10.0 \text{ HP}$ drowning damage per second. Survival outside a sealed shelter is impossible.

#### Seasonal Migrations
Every 15 cycles, the season shifts, changing the ecosystem dynamics.

| Season | Meteorological Characteristics | Fauna Behavior | Flora Spawn Shifts |
| :--- | :--- | :--- | :--- |
| **The Great Drizzle** | Standard 10-minute cycles. Mild wind. Moderate rainfall warnings. | Normal distribution of predators and prey. | Standard balance of items and fruits. |
| **The Torrent** | Cycle length reduced to $450\text{s}$. Rising water tables occur earlier. | Predators are highly aggressive due to food scarcity; many migrate to high-altitude zones. | Bouncy Spore-Pads grow in abundance, aiding vertical evasion. |
| **The Mist-Fall** | Permanent heavy fog (reduced visibility). Rain cycles are replaced by thick acid fog. | Blind predators dominate. Non-photophobic creatures migrate deep underground. | Light-Emitting Pods and Echo Locators spawn on the surface. |
| **The Dry Spell** | Cycle length extended to $900\text{s}$. No water rises, but ambient heat causes dehydration. | Creatures cluster around remaining water basins. Aquatic predators are landlocked. | Shield Fruits dry out, losing defensive capability but yielding double calories. |

---

## 6. Implementation Notes & Technical Constraints

1. **ECS/OOP Design:** Use components for state handling (`MetabolicSystem`, `StatusEffectManager`) attached to standard GameObjects. Physics are fully handled by standard Unity 2D physics or equivalent, with customization on contact solvers to handle latching joints.
2. **Deterministic Physics:** Ensure physics cycles run on a fixed timestep ($0.02\text{s}$) to prevent spears from tunneling through thin colliders or snapping joints from creating infinite energy glitches.
3. **Save Game Serialization:** Shelters must serialize the player state:
   ```json
   {
     "cycle_number": 42,
     "current_season": "TheTorrent",
     "player_calories": 82.5,
     "player_hydration": 100.0,
     "player_attunement_tier": 3,
     "is_starved_state": false,
     "inventory_hand_left": "Spear_Bone",
     "inventory_hand_right": "Spore_Bomb",
     "inventory_back_slot": "Grappling_Vine_Item"
   }
   ```
4. **Camera Effects:** Camera shake should be coupled directly to muscular fatigue, stun impact, and thunder claps to reinforce physical impact immersion.
