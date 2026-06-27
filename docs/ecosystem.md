# Drizzlet: Procedural Ecosystem & Creature Design Document
**Technical Architecture and Simulation Specification**

This document details the systems and mathematical models governing the procedural generation, physics-based locomotion, sensory perception, and ecological behaviors of the fauna in *Drizzlet*. The goal is to construct a self-sustaining, reactive ecosystem where creatures behave dynamically based on physical constraints and physiological needs, adapting to the game's atmospheric conditions (rain, humidity, wind).

---

## 1. Procedural Creature Generation

Creatures in *Drizzlet* are generated programmatically at runtime, deriving their structural topology, physical attributes, surface appearance, and locomotion mechanics from a genetic seed (a 128-bit genome key).

```mermaid
graph TD
    Genome[128-bit Genome Key] --> MorphEngine[Morphology Engine]
    Genome --> SurfaceShader[Surface Material & Shader]
    Genome --> AppendageFactory[Appendage Generator]
    
    MorphEngine --> RigidBodySystem[DAG Rigidbody Skeleton]
    AppendageFactory --> IKEngine[FABRIK/CCD IK Solver]
    RigidBodySystem --> PhysSim[Active Ragdoll Solver]
    IKEngine --> PhysSim
    
    PhysSim --> Locomotion[Procedural Gait Engine]
```

### 1.1 Morphology and Segmentation
Every creature is modeled as a hierarchical structure of rigid bodies forming a **Directed Acyclic Graph (DAG)** of body segments.

*   **Segment Hierarchy:** The primary axis is the spine. It consists of a Head segment, followed by $N$ spine segments (where $N \in [1, 10]$), and terminating in an optional Abdomen/Tail segment.
*   **Segment Parametrization:** Each segment $i$ is defined by a local coordinate system and a set of morphological parameters determined by the genome:
    *   **Dimension Vector:** $\mathbf{d}_i = (l_i, w_i, h_i)$ representing length, width, and height.
    *   **Mass & Inertia:** $m_i$ calculated using volume and density parameters, determining the torque requirements for movement.
    *   **Joint Constraints:** The rotational limits between segment $i$ and parent $i-1$ are defined as spherical angular limits:
        $$\theta_{\text{pitch}} \in [\theta_{\text{p\_min}}, \theta_{\text{p\_max}}], \quad \theta_{\text{yaw}} \in [\theta_{\text{y\_min}}, \theta_{\text{y\_max}}], \quad \theta_{\text{roll}} \in [\theta_{\text{r\_min}}, \theta_{\text{r\_max}}]$$

```
          [Head]
            | (2 DOF spherical joint)
         [Spine 1] --- (Bilateral joints) --- [Limb L1 / R1]
            |
         [Spine 2]
            |
         [Spine 3] --- (Bilateral joints) --- [Limb L2 / R2]
            |
         [Tail]
```

### 1.2 Surface Representation: Skin, Shaders, and Coloration
Creature textures are generated procedurally using shaders and reaction-diffusion simulations to avoid repetitive texture memory overhead.

#### 1.2.1 Reaction-Diffusion Pattern Generation
To simulate biological skin patterns (stripes, spots, labyrinths), we run a localized Gray-Scott model simulation on a low-resolution surface grid, which is then mapped as a coordinate space for high-resolution fragment shading:
$$\frac{\partial u}{\partial t} = D_u \nabla^2 u - uv^2 + F(1-u)$$
$$\frac{\partial v}{\partial t} = D_v \nabla^2 v + uv^2 - (F+k)v$$
*   $u, v$: Concentration of inhibitor and activator morphogens.
*   $D_u, D_v$: Diffusion coefficients.
*   $F$: Feed rate (governs spot spacing).
*   $k$: Kill rate (governs line thickness).

By varying $F \in [0.010, 0.090]$ and $k \in [0.045, 0.070]$ across the body segments using a Perlin noise map, a single creature can exhibit transitionary skin patterns (e.g., spots on limbs transitioning to stripes on the torso).

#### 1.2.2 Procedural Fragment Shader Features
The creature material shader runs dynamically and utilizes the following parameters:
*   **Albedo Color Interpolation:** Linear interpolation between three genetically derived pigment colors (Primary, Secondary, Accent) modulated by the reaction-diffusion output $v$.
*   **Wetness and Rain-Slick Effect:** *Drizzlet*'s rain systems dynamically update the global environment variables. The creature shader references a `Wetness` parameter $W \in [0, 1]$:
    $$\text{Roughness}_{\text{final}} = \text{Roughness}_{\text{base}} \cdot (1.0 - 0.85 W)$$
    $$\text{Specular}_{\text{final}} = \text{Mix}(\text{Specular}_{\text{base}}, 0.95, W)$$
    This gives creatures a wet, glistening appearance when exposed to rain, changing their visual reflectivity.
*   **Bioluminescence Patterning:** An emission mask generated via a high-frequency simplex noise field $N(\mathbf{x})$, thresholded by a biological energy value $E_{\text{bio}}$:
    $$\text{Emission} = \text{Color}_{\text{emission}} \cdot \max\left(0.0, N(\mathbf{x}) \cdot \sin(\omega t + \phi_i) - (1.0 - E_{\text{bio}})\right)$$

### 1.3 Procedural Appendages
Appendages are attached bilaterally or radially to designated spine nodes. An appendage definition specifies:
1.  **Attachment Node Index:** Which spine segment the appendage sprouts from.
2.  **Symmetry Mode:** Bilateral (symmetrical across the sagittal plane) or Radial (e.g., starfish structures).
3.  **Limb Segments:** A chain of $M$ segments (where $M \in [1, 4]$) acting as bones connected by rotary/hinge joints.
4.  **Functional Type:**
    *   *Stance/Locomotory:* Ending in a foot/grip pad with physical collision bounds.
    *   *Sensory:* High-flexibility, low-mass chains (antennae, whiskers) without collision, used for raycast-based physical sensing.
    *   *Tactile/Prehensile:* Tail or tentacle structures capable of grasping or wrapping around environmental anchors.

### 1.4 Procedural Locomotion
Locomotion in *Drizzlet* is physics-driven, removing standard linear root-motion animations. Instead, creatures interact with the environment via physics impulses.

#### 1.4.1 Active Ragdoll Physics (PD Controller Joint Torque)
Each joint in the skeletal DAG is driven by a Proportional-Derivative (PD) controller. To move, the creature's locomotion system computes a target relative orientation $\theta_d$ for each joint. The physics solver then applies a correction torque $\tau$ to the joint bodies:
$$\tau = K_p(\theta_d - \theta) - K_d \omega$$
*   $\theta$: Current relative joint angle.
*   $\omega$: Current relative angular velocity.
*   $K_p$: Proportional gain (joint stiffness/strength).
*   $K_d$: Derivative gain (damping factor to prevent overshoot oscillations).

To simulate muscular fatigue or injury, $K_p$ is dynamically scaled downward:
$$K_p = K_{p\_max} \cdot \text{Stamina} \cdot (1.0 - \text{DamageFactor})$$

#### 1.4.2 Inverse Kinematics (IK) Solvers
To plant limbs realistically on uneven terrain, we deploy two IK algorithms depending on appendage type:

1.  **FABRIK (Forward And Backward Reaching Inverse Kinematics):** Used for locomotory limbs.
    *   *Forward Sweep:* Set the end-effector position to the target foot placement point $\mathbf{p}_{\text{target}}$. Iterate backward through the joint chain, placing each joint at the segment length distance along the line connecting it to the next resolved joint.
    *   *Backward Sweep:* Reset the root joint to its structural attachment anchor point on the spine. Iterate forward, placing each joint along the line to the previous resolved joint.
    *   *Constraint Phase:* Project joints back into their angular limits defined in Section 1.1 at each iteration step.
2.  **CCD (Cyclic Coordinate Descent):** Used for highly segmented tentacles or whiskers.
    *   Iterates from the tip to the root, rotating each joint to align the tip vector with the target vector. CCD is computationally lightweight for paths with high degrees of freedom, though it exhibits more serpentine paths.

```
FABRIK Algorithm Iteration Visualized:

Start:   (Root) O======O======O======x (Tip)      * Target [T]
Forward: (Root) O......O......O======X[T] (Tip snapped to Target)
Backward: (Root) O======O......O......O[T] (Root snapped to Anchor)
Result:  (Root) O======O======O======X[T] (Limb bent naturally)
```

#### 1.4.3 Terrain-Adapted Gaits (Walking & Crawling)
A centralized **Gait Engine** controls stance states. It models each leg as a state machine transitioning between **Stance** (foot on ground, bearing weight) and **Swing** (foot moving through the air to a new target point).

```mermaid
stateDiagram-v2
    [*] --> Stance : Initialize
    Stance --> Swing : Dist > StepThreshold AND OtherLegsStable
    Swing --> Stance : Contact Detected OR InterpolationComplete
```

*   **Target Step Positioning:** The gait engine calculates a predicted step landing vector $\mathbf{P}_{\text{step}}$ using the creature's current linear velocity $\mathbf{v}$ and angular velocity $\mathbf{\omega}$:
    $$\mathbf{P}_{\text{step}} = \mathbf{P}_{\text{joint\_anchor}} + \mathbf{v} \cdot \Delta t_{\text{swing}} + \mathbf{R} \cdot \mathbf{v}_{\text{offset}}$$
    A vertical raycast is fired down from $\mathbf{P}_{\text{step}}$ to find the exact terrain elevation $y_{\text{terrain}}$.
*   **Gait Coordination:**
    *   *Hexapod/Octopod (Tripod Gait):* Legs are split into two phase groups $\{A, B\}$. Group $A$ swings while Group $B$ is in stance, alternating.
    *   *Myriapod (Metachronal Wave):* Leg phases are offset by a continuous wave function: $\Phi_i = (\omega t - i \cdot \Delta \phi) \pmod{2\pi}$. This produces a fluid, centipede-like wave of leg placements.

#### 1.4.4 Swimming and Climbing
*   **Swimming (Undulatory Mechanics):** For aquatic or semi-aquatic morphs, the Gait Engine transitions to a sinusoidal spine wave. A lateral wave of target joint offsets is propagated down the spine:
    $$\theta_i(t) = A_i \sin\left(2\pi f t - i \cdot \phi_{\text{lag}}\right) + \theta_{\text{steer}}$$
    *   $A_i$: Amplitude profile (typically tapering from head to tail).
    *   $f$: Wave frequency (scaled by target speed).
    *   $\phi_{\text{lag}}$: Phase delay between adjacent vertebrae.
    *   $\theta_{\text{steer}}$: Offset angle to curve the spine and change direction.
    
    The physical translation is generated by the hydrodynamic force calculated for each segment $i$:
    $$\mathbf{F}_i = -\frac{1}{2} \rho C_n w_i l_i (\mathbf{v}_i \cdot \mathbf{n}_i)\mathbf{n}_i - \frac{1}{2} \rho C_t w_i l_i (\mathbf{v}_i \cdot \mathbf{t}_i)\mathbf{t}_i$$
    *   $\mathbf{n}_i, \mathbf{t}_i$: Normal and tangent vectors of segment $i$.
    *   $C_n, C_t$: Drag coefficients perpendicular and parallel to the segment axis ($C_n \gg C_t$).

*   **Climbing:** Vertical movement uses foot-anchoring algorithms. The IK system targets high-friction surfaces or vertical geometry walls. When a leg makes contact with a vertical surface, the joint is locked in physics space via a temporary constraint (a physical weld or high-limit joint), allowing the creature's body to pull itself up using the PD torque controllers.

---

## 2. Advanced Ecological Simulation

Fauna in *Drizzlet* do not follow static paths. They are governed by a **Utility-Based Decision Engine** that evaluates internal physiological needs alongside external environmental threats and opportunities.

```
       [Senses: Sight, Sound, Scent]  --> [World State Representation]
                                                     |
    [Internal Needs: Hunger, Fear, Comfort] ---------> [Utility Evaluator]
                                                     |
                                            (Select Highest Utility)
                                                     |
                                            [Behavior Execution]
                                            /        |        \
                                     (Forage)     (Flee)    (Flock)
```

### 2.1 Utility-Based Decision Making
At any tick, a creature selects the action $a^*$ from a set of possible behaviors $A$ that maximizes computed utility:
$$a^* = \arg\max_{a \in A} U(a)$$

The utility $U(a)$ of a behavior is calculated by combining internal drive values $D_k \in [0, 1]$ and environmental factor weights $W_{a,k}$:
$$U(a) = \prod_{k} f_{a, k}(D_k)$$
where $f_{a,k}(x)$ is a response curve transforming a raw drive value into action utility. These curves are represented mathematically as:
*   **Logistic Response (Threshold triggers like Fear):**
    $$f(x) = \frac{1}{1 + e^{-c (x - x_0)}}$$
*   **Exponential Decay (Curiosity decay over time):**
    $$f(x) = x^p \quad (p > 1.0)$$

#### Drive Update Formulae
*   **Hunger ($D_{\text{hunger}}$):** Increases linearly with metabolic activity and physical exertion.
    $$\frac{d D_{\text{hunger}}}{dt} = \alpha_{\text{metabolic}} + \beta_{\text{exertion}} \cdot ||\mathbf{v}||^2$$
*   **Fear ($D_{\text{fear}}$):** Rises instantly based on detected threats and decays over time when out of threat range.
    $$D_{\text{fear}}(t + \Delta t) = D_{\text{fear}}(t) + \sum_{i \in \text{Threats}} \frac{\text{Lethality}_i}{||\mathbf{x}_i - \mathbf{x}_{\text{self}}||^2} - \gamma_{\text{calm}} \Delta t$$
*   **Comfort ($D_{\text{comfort}}$):** Represents body temperature and dryness. High rainfall ($R$) and low shelter exposure reduce comfort for species not adapted to water.
    $$\frac{d D_{\text{comfort}}}{dt} = \delta_{\text{shelter}} - \lambda_{\text{rain}} \cdot R$$

### 2.2 AI Behavioral States and Transition Logic

| Behavioral State | Primary Triggers | Action/Steering Outputs |
| :--- | :--- | :--- |
| **Foraging** | $D_{\text{hunger}} > 0.4$, no threats present | Move toward closest food source scent gradient or visual match. |
| **Hunting** | $D_{\text{hunger}} > 0.6$, predator role | Stalk target. Maintain cover until within lunging distance. |
| **Fleeing** | $D_{\text{fear}} > 0.3$ | Steer away from threats (vector inversion). Seek nearest burrow/shelter. |
| **Exploring** | Low Hunger, Low Fear, High Curiosity | Wander using Lévy flights to sample new zones. Scent mark boundaries. |
| **Huddling/Resting** | Low Comfort (high wetness/cold) | Seek shelter. Cluster with pack members to reduce surface area exposure. |

### 2.3 Pack and Social Behavior
For social species, steering vectors are heavily modified by a flocking algorithm (Boids) integrated with hierarchical ranking.

$$\mathbf{a}_{\text{social}} = w_s \mathbf{a}_{\text{separation}} + w_c \mathbf{a}_{\text{cohesion}} + w_a \mathbf{a}_{\text{alignment}} + w_l \mathbf{a}_{\text{leader}}$$

1.  **Dynamic Leader Following:**
    Instead of resolving cohesion toward the group centroid $\mathbf{x}_{\text{centroid}}$, members steer toward the Alpha/Leader of the pack $\mathbf{x}_{\text{leader}}$, maintaining a distance offset to avoid collision.
2.  **Pack Hunting Formations:**
    When hunting large prey, a pack assigns roles dynamically based on relative distance and velocity vectors:
    *   *Driver:* Positions behind the prey, chasing it forward.
    *   *Flankers (Left/Right):* Steer parallel to the prey at an angle of $\pm 45^\circ$, restricting its lateral movement options.
    *   *Ambusher/Striker:* Anticipates prey direction, cutting off escape paths to corner the target.

### 2.4 Dynamic Food Chains and Population Simulation
The ecosystem maps biomass flow through defined trophic levels:

$$\text{Plants/Algae (Primary Producers)} \rightarrow \text{Herbivores (Consumers)} \rightarrow \text{Carnivores (Predators)}$$

To prevent population collapse or unchecked explosions, we implement local Lotka-Volterra dynamics with spatial limits (carrying capacity $K$) and rain-linked growth variables:

$$\frac{d H}{dt} = r(W) \cdot H \left(1 - \frac{H}{K(W)}\right) - \frac{a \cdot H \cdot P}{1 + a \cdot h \cdot H}$$
$$\frac{d P}{dt} = e \frac{a \cdot H \cdot P}{1 + a \cdot h \cdot H} - m \cdot P$$
*   $H$: Herbivore population density.
*   $P$: Predator population density.
*   $r(W), K(W)$: Plant growth rate and carrying capacity, dynamically scaled by soil moisture and rain level $W$.
*   $a$: Search rate of predators.
*   $h$: Handling/consumption time of prey.
*   $e$: Efficiency of converting prey biomass into predator offspring.
*   $m$: Natural mortality rate of predators.

---

## 3. Creature Sensory Systems

Creatures perceive the game world through distinct sensory modules. Information is collected asynchronously and stored in a short-term memory buffer (e.g., target locations decay in accuracy over time if not refreshed).

```
         +-------------------------------------------------------+
         |                      SENSORY APPARATUS                |
         +-------------------------------------------------------+
            /            |                      \              \
       [Sight Cone]  [Hearing Ears]     [Vibration Receptors] [Olfactory Pit]
            |            |                      |              |
       (Raycasting)  (Acoustic Attenuation)  (Substrate Waves) (Grid Diffusion)
            \            |                      /              /
         +-------------------------------------------------------+
         |                    SENSORY MEMORY                     |
         +-------------------------------------------------------+
```

### 3.1 Sight Lines (Optical)
Sight is modeled as a 3D/2D cone projection defined by an aperture angle $\alpha_{\text{fov}}$, maximum visual range $R_{\text{sight}}$, and color spectrum sensitivity.

*   **Visual Occlusion:** To check if an entity $E$ is visible, the sensory system performs a bounding volume visibility check, followed by a raycast from the creature's eye joint to the target's center of mass. Intersecting static terrain layers blocks sight.
*   **Acuity Modifiers:**
    *   *Lighting Level:* Rain clouds and night cycles scale down visual range.
    *   *Motion Saliency:* Static targets have low visual saliency $S$. Motion increases $S$:
        $$S = \text{Scale}_{\text{base}} + \gamma_{\text{motion}} \cdot ||\mathbf{v}_{\text{target}} - \mathbf{v}_{\text{self}}||$$
        A low-saliency target can only be detected at closer ranges, allowing camouflaged (non-moving) prey to escape detection.

### 3.2 Hearing
Sound events are instantaneous spherical waves emitted by physical impacts, movement, weather (thunder), or vocalizations. Each sound event is defined as a packet:
$$P_{\text{sound}} = (\mathbf{x}_{\text{origin}}, I_0, f)$$
*   $\mathbf{x}_{\text{origin}}$: World position of source.
*   $I_0$: Initial sound intensity (dB).
*   $f$: Frequency (Hz).

The intensity $I$ reaching a creature at distance $d$ is computed with atmospheric attenuation and rain-related damping:
$$I(d) = I_0 - 20\log_{10}(d) - \alpha_{\text{absorption}}(f, W) \cdot d$$
where $\alpha_{\text{absorption}}$ is the absorption coefficient, which increases with air humidity/wetness $W$ (especially for high frequencies).
If $I(d) > \text{Threshold}_{\text{hearing}}$, the creature registers the sound, adding the calculated source direction vector to its sensory memory buffer.

### 3.3 Vibration Sensing (Seismic)
Particularly useful for blind subterranean or water-surface dwelling creatures, vibration sensing detects wave propagation through solid ground or water surfaces.
*   **Vibrational Amplitude:** A physical interaction (e.g., a footfall of mass $m$ landing at velocity $v$) generates a surface wave of amplitude:
    $$A_{\text{vib}}(d) = \frac{m \cdot ||\mathbf{v}||^2}{d^{\eta}}$$
    where $\eta \in [1.0, 2.0]$ depending on substrate density (mud attenuates faster than solid bedrock).
*   **Directional Determination:** Creatures with bilateral vibration sensors (e.g., left and right leg sensors) calculate arrival time delay ($\Delta t$) and amplitude differences between sensors to determine target direction, even without line of sight.

### 3.4 Scent Tracking (Olfactory)
The scent system is simulated via a 2D grid overlaying the game map. Odors are modeled as particles diffusing through space, carried by wind vectors.

#### 3.4.1 Diffusion-Advection Equation
The concentration $C_k$ of scent type $k$ in grid cell $(x, y)$ is updated per frame:
$$\frac{\partial C_k}{\partial t} = D \nabla^2 C_k - \mathbf{v}_{\text{wind}} \cdot \nabla C_k - \lambda_{\text{decay}} C_k + S_k$$
*   $D$: Diffusion rate.
*   $\mathbf{v}_{\text{wind}}$: 2D wind velocity vector (dynamically driven by the storm system).
*   $\lambda_{\text{decay}}$: Scent evaporation rate (increased by heavy rain washing away particles).
*   $S_k$: Source emission rate (creatures continuously emit their scent into their current grid cell).

#### 3.4.2 Scent Steer Navigation
To track a scent, the creature samples the grid at its nose position and two points offset laterally (left and right nostrils). It then steers toward the gradient of highest concentration:
$$\mathbf{v}_{\text{olfactory\_steer}} = \nabla C_k = \left(\frac{\partial C_k}{\partial x}, \frac{\partial C_k}{\partial y}\right)$$

---

## 4. Examples of Procedurally Generated Creature Archetypes

Using the rules and systems detailed above, the generation engine creates distinct ecological niches. Below are four archetypes generated from specific genomic seeds.

### 4.1 Archetype A: The Hydro-Strider (*Hydrometra cursor*)
A surface-skimming consumer adapted to open water pools and marshlands.

```
       Morphology: Wide 6-Leg Configuration
       ====================================
               
                /-\       <- Segmented Head
               |   |
                \-/
                 |
             ===[T1]===   <- Front legs (Tactile/Grip)
                 |
             ===[T2]===   <- Middle legs (Paddle/Skate)
                 |
             ===[T3]===   <- Rear legs (Steering/Balance)
                 |
               [Ab]       <- Light, hydrodynamic abdomen
```

*   **Morphological Parameters:**
    *   *Segments:* 4 spine joints, highly elongated. Mass is minimized to decrease weight.
    *   *Appendages:* 6 long, thin, double-jointed legs. The contact pads have hydrophobic surface parameters (friction coefficient $\mu \approx 0.01$).
*   **Locomotion:**
    *   *Type:* Surface-tension skating.
    *   *Gait:* Alternating tripod gait. The middle legs act as primary thrust paddles, applying force parallel to the water's surface, while front and rear legs slide.
*   **Sensory System:**
    *   *Dominant:* High-sensitivity Vibration Sensing. Receptors on leg joints detect ripples in the water surface ($A_{\text{vib}}$ threshold $\approx 10^{-6}$ units).
    *   *Weak:* Sight is limited to a narrow $30^\circ$ vertical cone to watch for airborne predators.
*   **Behavioral Niche:**
    *   Skims water bodies feeding on insects trapped in the surface tension. They use vibration scent grids to navigate toward struggling prey. During heavy downpours, they seek shelter under large leaves to avoid kinetic impacts from raindrops.

### 4.2 Archetype B: The Mycelial Burrower (*Fungus talpa*)
A blind, heavily armored decomposer inhabiting subterranean soil layers.

```
       Morphology: Heavy Segmented Vermiform
       =====================================
       
             (XXXXX)      <- Blind, spade-like head
            (XXXXXXX)
             |  |  |      <- Heavy clawed digging limbs
            [Segment 1]
            [Segment 2]
            [Segment 3]   <- Dense, armored chitin plates
            [Segment 4]
             \     /
              \___/       <- Short, muscular tail
```

*   **Morphological Parameters:**
    *   *Segments:* 12 short, high-diameter cylindrical segments. Chitinous shell plates.
    *   *Appendages:* 6 short, thick digging limbs clustered around the front 3 segments, terminating in flat spade claws.
*   **Locomotion:**
    *   *Type:* Peristaltic crawling and burrowing.
    *   *Mechanics:* Sequential compression and expansion of body segments. Armored plates grip the soil, and spade claws clear dirt.
*   **Sensory System:**
    *   *Dominant:* Olfactory (large scent cavities) and Seismic sensing.
    *   *Blind:* Sight is completely absent ($R_{\text{sight}} = 0$).
*   **Behavioral Niche:**
    *   Solitary detritivore. Slowly tunnels through soil grids eating decaying root systems and fungal mycelia. If seismic sensors register heavy steps above, it burrows deeper to avoid predators. Scent-marks tunnels to warn rival burrowers away.

### 4.3 Archetype C: The Slick-Skinned Phosphor (*Nox coruscans*)
A swift, amphibious nocturnal predator.

```
       Morphology: Sleek Quadruped with Tail
       =====================================
       
                 O-O      <- Head with large eyes
                  |
             o===[T1]===o <- Front leg joints
                  |
                 [S2]
                  |
             o===[T3]===o <- Rear leg joints
                  |
               ~~~~~~     <- Sinusoidal tail paddle
```

*   **Morphological Parameters:**
    *   *Segments:* 6 spine joints, highly flexible. Skin is smooth and highly mucus-slicked (zero friction when wet).
    *   *Appendages:* 4 webbed limbs for amphibious movement, 1 long muscular tail functioning as a swimming fin.
*   **Locomotion:**
    *   *Land:* Quadrupedal trot gait, low to the ground.
    *   *Water:* Lateral tail undulation (swimming wave) while limbs fold back against the body to reduce hydrodynamic drag.
*   **Sensory System:**
    *   *Dominant:* Large eyes optimized for low-light conditions. High motion-saliency detection.
    *   *Special:* Uses bioluminescent flashes (emitted from lateral neck patches) to stun prey visually before striking.
*   **Behavioral Niche:**
    *   Pack predator. Lurks in dark forest pools. When rain starts, their wetness-dependent skin parameters maximize efficiency. Packs coordinate hunts, chasing prey toward the water where they hold the dynamic speed advantage.

### 4.4 Archetype D: The Thorn-Shell Ambusher (*Siliceus insidiator*)
A heavily camouflaged, territorial ambush predator.

```
       Morphology: Low-Profile Carapaced Hexapod
       =========================================
       
               /\__/\     <- Camouflaged horn plates
              /      \
            ==  [C]  ==   <- Central mass carapace
             \ \ / \ /
             [L][L][L]    <- 6 low-profile legs under carapace
```

*   **Morphological Parameters:**
    *   *Segments:* Flat, circular central body cluster. The dorsal side is covered in jagged, rock-like chitin growths.
    *   *Appendages:* 6 multi-jointed legs tucked beneath the carapace shell, 2 hidden front pincers with high muscle leverage ($K_p$ torque factor).
*   **Locomotion:**
    *   *Type:* Low-profile crawling.
    *   *Speed:* Very slow base movement, but capable of high-velocity lunges utilizing stored elastic energy in joint springs.
*   **Sensory System:**
    *   *Sight:* $360^\circ$ low-resolution visual array along carapace rim to detect movement from any angle.
    *   *Vibration:* Detects footsteps of approaching prey.
*   **Behavioral Niche:**
    *   Ambush predator. Sits motionless in stony areas or muddy hollows, rendering its visual saliency near zero. When a target moves within strike range (detected via vibration and sight), the utility for *Lunge* overrides all others, triggering a rapid spring release toward the target. Highly aggressive and territorial; will attack anything entering its immediate domain.

---

## 5. Technical Implementation Guidelines

### 5.1 Physics Setup in Python/Pygame
Since Pygame is the core rendering and windowing technology, physics simulation of active ragdolls requires integration of a 2D physics library such as **Pymunk** (a Python wrapper for Chipmunk2D) or a custom Verlet integration loop.

For Verlet-based segment simulation:
```python
class Segment:
    def __init__(self, pos, mass):
        self.pos = pygame.Vector2(pos)
        self.prev_pos = pygame.Vector2(pos)
        self.acceleration = pygame.Vector2(0, 0)
        self.mass = mass

    def update(self, dt):
        temp = pygame.Vector2(self.pos)
        # Verlet Integration
        self.pos += (self.pos - self.prev_pos) + self.acceleration * dt * dt
        self.prev_pos = temp
        self.acceleration = pygame.Vector2(0, 0) # Reset forces
```

Joint constraints are enforced by iteratively adjusting positions:
```python
def resolve_link(seg_a, seg_b, target_dist):
    delta = seg_b.pos - seg_a.pos
    dist = delta.length()
    if dist == 0: return
    diff = target_dist - dist
    percent = diff / dist / 2.0
    offset = delta * percent
    
    # Distribute adjustment based on inverse mass
    inv_m_a = 1.0 / seg_a.mass
    inv_m_b = 1.0 / seg_b.mass
    total_inv_mass = inv_m_a + inv_m_b
    
    seg_a.pos -= offset * (inv_m_a / total_inv_mass)
    seg_b.pos += offset * (inv_m_b / total_inv_mass)
```

### 5.2 Performance Optimization: Tiered LOD Simulation
Simulating hundreds of active ragdolls with complex IK and scent grids is computationally intensive. We implement a **Sensory/Physics Level of Detail (LOD)** system:

1.  **LOD 0 (Near Player - < 200 units):** Full active ragdoll physics, active joint PD controllers, full IK foot placement, full sensory raycasts.
2.  **LOD 1 (Medium - 200 to 800 units):** Kinematic movement (spline-based leg positioning, no active physics joints), simplified sensory updates (grid-based line of sight checks without raycasts).
3.  **LOD 2 (Far - > 800 units / Offscreen):** Abstracted simulation. The creature is represented purely as a state vector:
    $$\mathbf{X} = (\mathbf{x}, \mathbf{v}, D_{\text{hunger}}, D_{\text{fear}}, \text{State})$$
    Movement is resolved via simple pathfinding/steering vectors without simulating individual limbs or physics bodies.
