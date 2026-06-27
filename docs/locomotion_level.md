# Drizzlet: Player Species, Locomotion, and Procedural Level Traversal Validation
**Sub-Design Document v1.1.0**

This document details the mechanics, mathematical specifications, physics equations, data structures, and procedural generation constraints governing player movement and level traversal validation in *Drizzlet*. The core design pillar of *Drizzlet* is **deep mechanical asymmetry**: the game features 8 playable alien species, each possessing a completely distinct, mathematically defined locomotion system. To accommodate this, the procedural level generator utilizes a specialized validation pipeline to guarantee traversability and cooperative solvability for all selected species.

---

## 1. Playable Alien Species & Locomotion Systems

### Overview Matrix

| Species | Archetype | Core Locomotion Style | Unique Active Ability | Mass Class | Primary Environmental Interface | Mathematical Model Framework |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Myxophage** | Fluidic Blob | Viscoplastic Rolling & Squeezing | Phase-Field Membrane Fission | Light (variable) | Capillary Vents & Gratings | Herschel-Bulkley Continuum & Cahn-Hilliard Phase-Field |
| **Scolopendrid** | Centipede | Multi-Legged Wall-Walking | Chitin Anchor | Heavy | Ceilings & Overhangs | Kuramoto Phase Coupled Oscillators & Jacobian FABRIK |
| **Pterovelum** | Glider | Aerodynamic Gliding & Flapping | Thermal Uplift | Light | Open Chasms & Draft Vents | Goman-Khrabrov Dynamic Stall & Unsteady Aerodynamics |
| **Adhesipod** | Sticky Gecko | Directional Wall-Adhesion | Chromatophore Camouflage | Medium-Light | Slick Sheer Surfaces | Johnson-Kendall-Roberts (JKR) Contact & Kendall Peeling |
| **Saltator** | Spring-Leg | Elastic High-Jumping | Seismic Impact | Medium-Heavy | Vertically Tiered Platforms | Hill-Type Muscle-Tendon & Hunt-Crossley Impact Damping |
| **Bathynaut** | Cephalojet | Aquatic Jet Propulsion | Cavitation Shockwave | Medium | Flooded Channels & Waterfalls | Variable Mass Momentum & Rayleigh-Plesset Cavitation |
| **Geo-Borer** | Worm | Peristaltic Soil Burrowing | Subterranean Sonar | Heavy | Soft Earth & Sedimentary Veins | Mohr-Coulomb Soil Penetration & Cavity Expansion |
| **Glossa-Raptor** | Climber | Elastic Grapple-Tongue Swing | Lasso-Pull / Whip-Trigger | Medium | Ceiling Anchors & Exposed Pipes | Fractional Viscoelastic Maxwell-Kelvin-Voigt & Lagrangian Swing |

---

### Detailed Species Deep Dives

```mermaid
graph TD
    A[Player Input] --> B{Active Species}
    B -->|Myxophage| C[Herschel-Bulkley MPM Solver]
    B -->|Scolopendrid| D[Kuramoto Metachronal Gait & FABRIK]
    B -->|Pterovelum| E[Dynamic Stall Aerodynamic Solver]
    B -->|Adhesipod| F[JKR Micro-Spatula Adhesion]
    B -->|Saltator| G[Hill-Type Muscle Elastic Spring]
    B -->|Bathynaut| H[Variable Mass Jet & Rayleigh-Plesset]
    B -->|Geo-Borer| I[Mohr-Coulomb Cavity Expansion]
    B -->|Glossa-Raptor| J[Fractional Viscoelastic Cable Swing]
```

#### 1. Myxophage (*Amorphus Visco* - The Mucilag-X8 "Gloop")
*   **Morphology:** A semi-cohesive, non-Newtonian viscoplastic fluid blob organized around a dense, floating central nucleus. Lacks a rigid skeleton. Can dynamically alter its surface tension and apparent viscosity.
*   **Lore:** Hailing from the deep silt swamps of Gliese 667Cc, the Myxophage is a colonial single-celled super-organism. It navigates environments by pulling its fluid mass through capillary pressure, feeding on microbes trapped in sedimentary layers.
*   **Unique Ability - Membrane Fission:** The player can split a portion of their volume (up to 50%) to leave as a stationary pressure plate depressor or decoy. Alternatively, the player can compress their volume down to 10% of normal size to squeeze through tiny drainage pipes and gratings, though they cannot jump or attack in this state.
*   **Locomotion Physics Formulation:**
    *   **Viscoplastic Navier-Stokes Integration:** The internal state of the Myxophage is modeled as a non-Newtonian fluid governed by the incompressible Navier-Stokes equations. The Cauchy stress tensor $\boldsymbol{\sigma}$ is decomposed into hydrostatic pressure $p$ and a deviatoric stress tensor $\boldsymbol{\tau}$:
        $$\boldsymbol{\sigma} = -p \mathbf{I} + \boldsymbol{\tau}$$
        The deviatoric stress is related to the strain rate tensor $\mathbf{D} = \frac{1}{2}(\nabla \vec{v} + (\nabla \vec{v})^T)$ via:
        $$\boldsymbol{\tau} = 2 \mu_{\text{app}}(\dot{\gamma}) \mathbf{D}$$
        where the apparent viscosity $\mu_{\text{app}}$ is computed based on the second invariant of $\mathbf{D}$, defined as the shear rate $\dot{\gamma} = \sqrt{2 \mathbf{D} : \mathbf{D}}$:
        $$\mu_{\text{app}}(\dot{\gamma}) = \begin{cases} 
        \eta_0, & \text{if } \tau_c > \|\boldsymbol{\tau}\| \\
        \frac{\tau_y}{\dot{\gamma}} + K \dot{\gamma}^{n-1}, & \text{if } \tau_c \le \|\boldsymbol{\tau}\| 
        \end{cases}$$
        Here, $\tau_y$ is the yield stress of the membrane-mass system, $K$ is the fluid consistency index, $n$ is the flow behavior index (with $n < 1$ inducing pseudoplastic shear-thinning for rapid squeezing, and $n > 1$ inducing dilatant shear-thickening under sudden impact forces), and $\eta_0$ is the pre-yield zero-shear viscosity (modeled as $10^6 \text{ Pa}\cdot\text{s}$ to mimic a solid-like gel state).
    *   **Phase-Field Membrane Fission:** Membrane division and coalescence are tracked using a Cahn-Hilliard phase-field formulation. The phase variable $\phi(\vec{x}, t) \in [-1, 1]$ represents the volume fraction, where $\phi = 1$ is the fluidic core and $\phi = -1$ is the gaseous atmosphere. The evolution of $\phi$ satisfies:
        $$\frac{\partial \phi}{\partial t} + \vec{v} \cdot \nabla \phi = \nabla \cdot (M \nabla \mu)$$
        $$\mu = \frac{d\Psi(\phi)}{d\phi} - \epsilon^2 \nabla^2 \phi$$
        where $M$ is the chemical mobility, $\Psi(\phi) = \frac{1}{4}(\phi^2 - 1)^2$ is the double-well energy potential, and $\epsilon$ is the interface parameter controling surface tension energy $\sigma_{\text{st}} = \frac{2\sqrt{2}}{3} \frac{\epsilon}{M}$. Splitting is triggered when the kinetic energy of a pulling impulse exceeds the total interface energy $\int_{\Gamma} \sigma_{\text{st}} \, dA$.

#### 2. Scolopendrid Strider (*Myriapod-9*)
*   **Morphology:** Elongated, segmented chitinous exoskeleton with 24 independent, needle-pointed legs. Highly flexible segmented spine allows for extreme contortion.
*   **Lore:** Native to the dense cavern systems of Kepler-186f, the Scolopendrid Strider is a predatory arthropod that hunts on cave ceilings, dropping down on unsuspecting prey.
*   **Unique Ability - Chitin Anchor:** The strider locks all 24 claws into the terrain, becoming completely immune to knockback, wind currents, and gravity. While anchored, it can act as a bridge for lighter teammates or pull heavy machinery.
*   **Locomotion Physics Formulation:**
    *   **Metachronal Wave Gait Generator:** Instead of independent steps, leg coordination is governed by a system of coupled non-linear phase oscillators (the Kuramoto model). Each of the 24 legs is modeled as a phase oscillator $\theta_i \in [0, 2\pi]$:
        $$\frac{d\theta_i}{dt} = \omega_i + \sum_{j=1}^{24} K_{ij} \sin(\theta_j - \theta_i - \psi_{ij})$$
        where $\omega_i$ is the target step frequency, $K_{ij}$ is the coupling coefficient between leg $i$ and leg $j$, and $\psi_{ij}$ is the target phase difference. The phase $\theta_i$ determines the stance phase ($\theta_i \in [0, \pi]$) and swing phase ($\theta_i \in [\pi, 2\pi]$). Tripod gaits ($\psi_{ij} = \pi$ for alternating sets) are automatically transitioned to metachronal wave gaits ($\psi_{ij} = \frac{2\pi}{24}$ for continuous waves) as the forward velocity increases.
    *   **Joint Jacobian & Analytical FABRIK Solver:** Each of the 24 limbs consists of a 3-joint (hip, knee, ankle) serial chain. The joint angle vector $\vec{q} = [\theta_1, \theta_2, \theta_3]^T$ is resolved using a Jacobian pseudoinverse solver with null-space projection for posture optimization:
        $$\Delta \vec{q} = J^+(\vec{q}) \Delta \vec{x} + (\mathbf{I} - J^+ J)\nabla H(\vec{q})$$
        where $J^+ = J^T (J J^T)^{-1}$ is the Moore-Penrose pseudoinverse of the kinematic Jacobian $J = \frac{\partial \vec{x}_{\text{foot}}}{\partial \vec{q}}$, and $H(\vec{q})$ is a potential function designed to maximize distance from joint physical limits:
        $$H(\vec{q}) = \sum_{k=1}^3 \left( \frac{\theta_k - \theta_{k,\text{mid}}}{\theta_{k,\text{max}} - \theta_{k,\text{min}}} \right)^2$$
        This formulation ensures that limbs smoothly fold and extend while maintaining contact on complex 3D overhanging rock geometry.
    *   **Dynamic Surface Normal Alignment:** The local up-vector of segment $i$ is calculated as the average surface normal of its supporting legs:
        $$\vec{N}_i = \frac{1}{|K_i|} \sum_{k \in K_i} \vec{n}_k$$
        where $K_i$ is the set of active leg contacts for segment $i$, and $\vec{n}_k$ is the normal at contact point $k$.

#### 3. Pterovelum (*Aero-Velum "Vesper"*)
*   **Morphology:** Ultra-lightweight hollow bone structure. A thin, vascular, leathery membrane (patagium) extends from the forelimbs to the hindlegs. Possesses small clawed digits for climbing vertical walls before takeoff.
*   **Lore:** The Pterovelum inhabit the high canopy layers and open gas vents of the forested moon Pandora-B. They rely on thermal plumes to stay airborne indefinitely without expending metabolic energy.
*   **Unique Ability - Thermal Uplift & Dive Slam:** When positioned over a heat source or thermal vent, the Pterovelum gains an upward acceleration boost. Conversely, entering a steep dive transfers gravitational potential energy into forward kinetic velocity, culminating in a shockwave slam when colliding with the ground.
*   **Locomotion Physics Formulation:**
    *   **Unsteady Aerodynamics & Goman-Khrabrov Dynamic Stall:** Gliding dynamics are subject to dynamic stall during high-frequency pitch adjustments, where flow separation is not instantaneous. We define a state variable $x_{\text{stall}} \in [0, 1]$ representing the fraction of attached boundary layer:
        $$\tau_1 \frac{d x_{\text{stall}}}{dt} + x_{\text{stall}} = x_{\text{eq}}(\alpha - \tau_2 \dot{\alpha})$$
        where $\alpha$ is the angle of attack, $\dot{\alpha}$ is its rate of change, and $\tau_1, \tau_2$ are characteristic relaxation times. The dynamic lift and drag coefficients are:
        $$C_L(\alpha, x_{\text{stall}}) = C_{L,\text{pot}}(\alpha) x_{\text{stall}} + C_{L,\text{sep}}(\alpha)(1 - x_{\text{stall}})$$
        $$C_D(\alpha, x_{\text{stall}}) = C_{D,0} + \frac{C_L(\alpha, x_{\text{stall}})^2}{\pi e AR}$$
        where $AR = \frac{b^2}{S}$ is the aspect ratio of the patagium, $e$ is the Oswald efficiency factor, and $C_{D,0}$ is the zero-lift parasite drag.
    *   **Thermal Plume Interactions:** Thermal columns are modeled as vertical fluid velocity fields $W_{\text{thermal}}(r, z)$ satisfying a Gaussian distribution relative to the plume core radius $R_c$:
        $$W_{\text{thermal}}(r, z) = W_{\text{max}} \cdot \exp\left(-\left(\frac{r}{R_c(z)}\right)^2\right) \cdot \left(1 - \frac{z}{H_{\text{plume}}}\right)$$
        The effective lift vector is rotated forward to generate thrust based on the gliding angle:
        $$\vec{F}_{\text{lift}} = \frac{1}{2} \rho \|\vec{v} + \vec{w}_{\text{thermal}}\|^2 S C_L \hat{n}_{\text{lift}}$$

#### 4. Adhesipod (*Gekko-Saurian "Tar-Pad"*)
*   **Morphology:** Low-slung reptilian body with specialized wide toe pads covered in billions of microscopic keratinous setae. Long prehensile tail used for rotational stabilization during jumps.
*   **Lore:** The Adhesipod evolved in the rain-slicked glass-rock cliffs of Tau Ceti e. Their unique molecular adhesion allows them to walk on vertical plates of polished obsidian or wet metal.
*   **Unique Ability - Chromatophore Camouflage:** By standing completely still on any surface, the Adhesipod matches its skin pattern to the surface texture, entering a stealth state that renders it invisible to optical sensors.
*   **Locomotion Physics Formulation:**
    *   **JKR Contact Mechanics & Seta Adhesion:** Adhesion on micro-structured surfaces is governed by the Johnson-Kendall-Roberts (JKR) theory. The contact area radius $a$ under a normal force load $P$ is given by:
        $$a^3 = \frac{R_{\text{seta}}}{E^*} \left( P + 3\pi \gamma R_{\text{seta}} + \sqrt{6\pi \gamma R_{\text{seta}} P + (3\pi \gamma R_{\text{seta}})^2} \right)$$
        where $R_{\text{seta}}$ is the radius of curvature of a single setal tip, $E^*$ is the composite elastic modulus of the keratinous pad, and $\gamma$ is the work of adhesion (surface energy interface parameter). The maximum tensile pull-off force (normal detachment threshold) is:
        $$F_{\text{pull-off}} = -\frac{3}{2} \pi \gamma R_{\text{seta}}$$
        The total normal adhesive force is $F_{\text{normal\_max}} = N_{\text{setae}} \cdot F_{\text{pull-off}}$, where $N_{\text{setae}} \approx 10^9$ is the active contact density.
    *   **Peeling Dynamics (Kendall's Formula):** The peeling force $F_{\text{peel}}$ for detaching the toe pad at an angle $\theta$ is formulated as:
        $$F_{\text{peel}}(\theta) = b \gamma \left( \frac{1}{1 - \cos\theta + \frac{F_{\text{peel}}}{2 E b d}} \right)$$
        where $b$ is the pad width, $d$ is the pad thickness, and $E$ is its Young's modulus. By rolling the toes (increasing $\theta \to 90^\circ$), the player reduces the required detachment force to almost zero, enabling frictionless, high-speed wall-running.

#### 5. Saltator (*Podolump "Salto"*)
*   **Morphology:** Heavy, pear-shaped body. The upper torso is small, but the lower limbs consist of massive, hydraulic-like leg joints bound by thick elastic tendons.
*   **Lore:** Evolving on the high-gravity world of HD 40307g, the Saltator developed hyper-dense musculature to overcome immense gravitational drag. They travel in massive, earth-shaking leaps across rocky plateaus.
*   **Unique Ability - Seismic Impact:** A high-altitude landing causes a kinetic shockwave that fractures weak floor tiles, damages enemies in a radius $R \propto h_{\text{fall}}$, and triggers physics interactions on nearby objects.
*   **Locomotion Physics Formulation:**
    *   **Hill-Type Muscle-Tendon Model:** The legs are modeled as active biological actuators combining a Contractile Element (CE), a Series Elastic Element (SE - representing the tendon), and a Parallel Elastic Element (PE - representing structural tissue stiffness). The total leg force $F_{\text{leg}}$ is:
        $$F_{\text{leg}} = F_{\text{SE}}(x_{\text{SE}}) = F_{\text{CE}}(x_{\text{CE}}, \dot{x}_{\text{CE}}, a(t)) + F_{\text{PE}}(x_{\text{PE}})$$
        The CE force depends on activation level $a(t) \in [0, 1]$, the force-length relationship $f_L(x_{\text{CE}})$, and the force-velocity relationship $f_V(\dot{x}_{\text{CE}})$:
        $$F_{\text{CE}} = a(t) F_{\text{max}} f_L(x_{\text{CE}}) f_V(\dot{x}_{\text{CE}})$$
        During charging, energy is stored in the non-linear tendon SE:
        $$E_p = \frac{1}{2} k_1 x_{\text{SE}}^2 + \frac{1}{3} k_2 x_{\text{SE}}^3$$
    *   **Hunt-Crossley Landing Impact Damping:** Upon landing, the force exerted on the ground is modeled to avoid the non-physical discontinuous damping forces of a linear Kelvin-Voigt spring-damper:
        $$F_{\text{contact}} = K_{\text{contact}} y^n + C_{\text{contact}} y^n \dot{y}$$
        where $y$ is the vertical penetration displacement into the ground, $K_{\text{contact}}$ is the elastic stiffness, $C_{\text{contact}}$ is the damping parameter, and the exponent $n = 1.5$ corresponds to spherical contact geometry.

#### 6. Bathynaut (*Siphon-Nautilus "Cephalojet"*)
*   **Morphology:** Hydrodynamic, muscular mantle enclosing a high-volume water cavity. A steerable, flexible siphon nozzle protrudes from the front. Outfitted with multiple auxiliary tentacles for gripping submerged terrain.
*   **Lore:** Deep-sea scavengers from the oceanic world Europa-Prime. The Bathynaut utilizes jet propulsion to dart through high-pressure trenches, filtering particulate organic matter.
*   **Unique Ability - Cavitation Shockwave:** Rapidly expelling all internal water reserves creates a localized high-pressure cavitation bubble. This generates a brief, massive propulsion boost (150% speed) and stuns any entity directly behind the jet nozzle.
*   **Locomotion Physics Formulation:**
    *   **Variable-Mass Propulsion & Drag:** Propulsion in water is governed by the conservation of momentum for a variable-mass system:
        $$m(t) \frac{d\vec{v}}{dt} = \vec{F}_{\text{thrust}} + \vec{F}_{\text{drag}} + \vec{F}_{\text{buoyancy}} - \dot{m}_{\text{exhaust}} \vec{v}$$
        where $\vec{F}_{\text{thrust}} = \dot{m}_{\text{exhaust}} \vec{v}_{\text{exhaust}}$, and $\vec{F}_{\text{drag}} = -\frac{1}{2} C_d \rho A \|\vec{v}\| \vec{v}$.
    *   **Rayleigh-Plesset Cavitation Shockwave:** The Cavitation Shockwave ability rapidly accelerates water through the nozzle, dropping local pressure below the vapor pressure limit $p_v$. The dynamic bubble radius $R(t)$ satisfies:
        $$R \ddot{R} + \frac{3}{2} \dot{R}^2 = \frac{1}{\rho_L} \left[ \left(p_0 - p_v + \frac{2\gamma}{R_0}\right) \left(\frac{R_0}{R}\right)^{3\kappa} - \frac{2\gamma}{R} - \frac{4\mu \dot{R}}{R} + p_v - p_\infty(t) \right]$$
        where $\gamma$ is liquid surface tension, $\mu$ is viscosity, and $\kappa$ is the polytropic index. When $p_\infty(t)$ recovers, the bubbles collapse at supersonic velocities ($R \to 0$), producing a localized shockwave impulse:
        $$I_{\text{shock}} = \int_{t_{\text{collapse}}} \Delta p(t) \, dt \propto \rho_L \left(R^2 \ddot{R} + 2R\dot{R}^2\right)$$
        which stuns enemies and fractures adjacent materials.

#### 7. Geo-Borer (*Annelid-Driller "Solem"*)
*   **Morphology:** Cylindrical worm-like body segmented into muscular rings. The head is a rotating, diamond-hard chitinous boring crown that can grind solid materials.
*   **Lore:** Subterranean engineers of the arid mining world Kepler-452b. The Geo-Borer burrows miles beneath the crust to construct complex thermal hive complexes, rarely visiting the surface.
*   **Unique Ability - Subterranean Sonar:** While burrowed, the Geo-Borer is blind to standard light but can emit low-frequency acoustic sweeps to reveal nearby hollow tunnels, ore veins, hazards, and moving entities through solid rock.
*   **Locomotion Physics Formulation:**
    *   **Mohr-Coulomb Soil Penetration:** Boring requires the diamond chitin drill to exceed the limit cavity pressure $p_L$ of the surrounding geological material:
        $$p_L = \sigma'_h \left( \frac{1 + \sin\phi}{1 - \sin\phi} \right) + c \cot\phi \left[ \left( \frac{1 + \sin\phi}{1 - \sin\phi} \right) - 1 \right] + \Delta P_{\text{dynamic}}$$
        where $c$ is the material cohesion, $\phi$ is the internal friction angle, and $\sigma'_h$ is the effective horizontal stress.
    *   **Peristaltic Propulsion Field:** Inside the borehole, locomotion is achieved by propagating radial expansion waves and longitudinal contractions:
        $$u(x, t) = u_0 \cos(kx - \omega t)$$
        $$r(x, t) = r_0 + w_0 \sin(kx - \omega t)$$
        The shear stress $\tau_{\text{soil}}$ generated at the soil boundary is integrated along the body length $L$:
        $$F_{\text{thrust}} = \int_0^L 2\pi r(x, t) \tau_{\text{soil}}(x, t) \, dx$$
        where $\tau_{\text{soil}}$ is computed via the Mohr-Coulomb shear criterion: $\tau_{\text{soil}} = c + \sigma_n \tan\phi$.

#### 8. Glossa-Raptor (*Chameleon-X "Lash"*)
*   **Morphology:** Lightweight, quad-pedal stance with a highly specialized hyoid bone apparatus. The mouth contains a coiled, muscular, mucus-coated tongue capable of rapid acceleration.
*   **Lore:** Native to the dense, low-gravity jungle columns of Gilese 581d. The Glossa-Raptor swings through high canopy layers, catching airborne insects with its elastic tongue.
*   **Unique Ability - Tongue Lash & Whip-Trigger:** The tongue can hook onto grapple points, but can also be used to grab distant physics objects (barrels, boxes, debris) and pull them toward the player, or trigger buttons and levers from a distance.
*   **Locomotion Physics Formulation:**
    *   **Fractional Viscoelastic Grapple:** The tongue is modeled as a fractional-order viscoelastic cable to replicate the power-law creep and stress relaxation of biological tissue. The stress-strain relation is governed by:
        $$\sigma(t) + \tau_{\sigma}^\alpha \mathbf{D}_t^\alpha \sigma(t) = E \left[ \epsilon(t) + \tau_{\epsilon}^\alpha \mathbf{D}_t^\alpha \epsilon(t) \right]$$
        where $\mathbf{D}_t^\alpha$ is the Caputo fractional derivative of order $\alpha \in (0, 1)$:
        $$\mathbf{D}_t^\alpha f(t) = \frac{1}{\Gamma(1-\alpha)} \int_0^t \frac{\dot{f}(\tau)}{(t-\tau)^\alpha} \, d\tau$$
        This formulation ensures smooth kinetic damping of the swing trajectory without artificial oscillations.
    *   **Lagrangian Swing Mechanics:** The swing trajectory is solved using Euler-Lagrange equations under a time-varying constraint vector $\Phi(r, \theta) = r - L(t) = 0$:
        $$\frac{d}{dt}\left(\frac{\partial \mathcal{L}}{\partial \dot{q}_k}\right) - \frac{\partial \mathcal{L}}{\partial q_k} = \lambda \frac{\partial \Phi}{\partial q_k}$$
        where $\mathcal{L} = \frac{1}{2}m(\dot{r}^2 + r^2\dot{\theta}^2) + mgr\cos\theta$ is the Lagrangian, and $\lambda$ is the Lagrange multiplier representing tension force.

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
| 3. Cooperative Multi-Agent Pathfinding Validation (MAPV)     |
|    - Simulate paths using Locomotion-Constrained CBS solver  |
|    - Detect lock-key dependencies and bottleneck rooms      |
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
The generator first designs a macro-structure of the level as an abstract graph $G = (V, E)$, where each vertex $v \in V$ represents a room volume, and each edge $e \in E$ represents a physical connection (doorway, shaft, vent). Edges are tagged with locomotion requirements based on their verticality, length, and shape:
*   `Tag_Vertical`: Requires climbing (Scolopendrid, Adhesipod), jumping (Saltator), flying (Pterovelum), or grappling (Glossa-Raptor).
*   `Tag_HorizontalChasm`: Requires flying (Pterovelum) or grappling (Glossa-Raptor).
*   `Tag_MicroPassage`: Requires fluid deformation (Myxophage).
*   `Tag_Subterranean`: Requires burrowing (Geo-Borer).
*   `Tag_Flooded`: Requires swimming (Bathynaut).

#### Phase 2: Micro-Room Layout Placement
Once the macro-graph is finalized, concrete room layouts are populated using Wave Function Collapse (WFC) and pre-designed structural templates. Each template possesses localized exit/entry sockets and metadata declaring its default traversability profile.

#### Phase 3: Cooperative Multi-Agent Pathfinding Validation (MAPV)
Before compiling the level, a background simulation executes a cooperative pathfinding agent for each species. The solver uses a localized navigation mesh containing special node types:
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

Below is the verification loop run on the background thread during level assembly. It implements a Locomotion-Constrained Multi-Agent Conflict-Based Search (LC-MAPF-CBS) to resolve cooperative pathfinding and state-dependent blocking.

```python
class State:
    def __init__(self, position, orientation, velocity, time, active_switches=None):
        self.position = position          # Vector3
        self.orientation = orientation    # Vector3 (surface normal)
        self.velocity = velocity          # Vector3
        self.time = time                  # float
        self.active_switches = active_switches or set() # Set of triggered level buttons

    def __eq__(self, other):
        return (self.position == other.position and 
                self.orientation == other.orientation and 
                self.time == other.time and 
                self.active_switches == other.active_switches)

    def __hash__(self):
        return hash((self.position.x, self.position.y, self.position.z, 
                     self.orientation.x, self.orientation.y, self.orientation.z, 
                     self.time, tuple(sorted(self.active_switches))))

class SpeciesLocomotionCapabilities:
    def __init__(self, species_type):
        self.type = species_type
        self.can_use_ground = True
        self.can_use_wall = (species_type in ["Adhesipod", "Scolopendrid"])
        self.can_use_ceiling = (species_type in ["Scolopendrid"])
        self.can_use_water = (species_type in ["Bathynaut"])
        self.can_use_silt = (species_type in ["Geo-Borer"])
        self.can_use_grapple = (species_type in ["Glossa-Raptor"])
        self.can_squeeze = (species_type in ["Myxophage"])
        
        self.max_step_height = 0.5 if species_type != "Saltator" else 2.5
        self.max_gap_jump = 2.0 if species_type != "Saltator" else 12.0
        self.required_clearance_diameter = 0.3 if species_type == "Myxophage" else 1.8

def verify_level_solvability(level_graph, active_species_list):
    """
    Validates that a path exists from entry to exit for all active species.
    Uses Conflict-Based Search to verify cooperative locks (e.g. key-door, pressure plates).
    """
    start_pos = level_graph.get_start_position()
    end_pos = level_graph.get_end_position()
    
    # Initialize high-level CBS root node
    root = HighLevelCBSNode()
    root.constraints = []
    root.cooperative_events = {} # Map of event_id -> time_activated
    
    # Compute low-level individual paths for each species
    for species in active_species_list:
        capabilities = SpeciesLocomotionCapabilities(species)
        path = find_individual_path(start_pos, end_pos, capabilities, root.constraints, root.cooperative_events)
        if not path:
            return {
                "success": False,
                "failing_species": species,
                "bottleneck_location": start_pos,
                "reason": "No single-agent path possible without environmental modification."
            }
        root.paths[species] = path
    
    # High-level search queue
    open_nodes = [root]
    
    while open_nodes:
        open_nodes.sort(key=lambda n: n.get_total_time())
        current_node = open_nodes.pop(0)
        
        # Check for conflicts between paths (e.g., one agent needs a door open which requires another agent to press a switch)
        conflict = current_node.find_first_conflict()
        if not conflict:
            return {"success": True, "validated_paths": current_node.paths}
        
        # Branch on conflict
        for branch_constraint in conflict.generate_branches():
            child = HighLevelCBSNode()
            child.constraints = current_node.constraints + [branch_constraint]
            child.cooperative_events = dict(current_node.cooperative_events)
            
            # Replan path only for the affected species
            affected_species = branch_constraint.species
            capabilities = SpeciesLocomotionCapabilities(affected_species)
            new_path = find_individual_path(start_pos, end_pos, capabilities, child.constraints, child.cooperative_events)
            
            if new_path:
                child.paths = dict(current_node.paths)
                child.paths[affected_species] = new_path
                open_nodes.append(child)
                
    return {
        "success": False,
        "reason": "Cooperative solvability validation failed. Level geometry contains unsolvable structural gaps."
    }

def find_individual_path(start_pos, end_pos, cap, constraints, cooperative_events):
    # A* over 3D state lattice incorporating dynamic constraints and milestones
    start_state = State(start_pos, Vector3.up, Vector3.zero, time=0.0)
    open_set = []
    open_set.append((0, start_state))
    came_from = {}
    g_score = {start_state: 0}
    
    while open_set:
        open_set.sort(key=lambda x: x[0])
        current = open_set.pop(0)[1]
        
        if distance(current.position, end_pos) < 1.5:
            return reconstruct_path(came_from, current)
            
        for neighbor in get_lattice_neighbors(current, cap):
            # Check physical and dynamic constraints (e.g., door closed unless switch triggered at t_switch < current.time)
            if is_constrained(neighbor, constraints, cooperative_events):
                continue
                
            tentative_g = g_score[current] + distance(current.position, neighbor.position)
            if neighbor not in g_score or tentative_g < g_score[neighbor]:
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g
                f_score = tentative_g + distance(neighbor.position, end_pos)
                open_set.append((f_score, neighbor))
                
    return None

class HighLevelCBSNode:
    def __init__(self):
        self.constraints = []
        self.cooperative_events = {}
        self.paths = {}

    def get_total_time(self):
        return sum(len(path) for path in self.paths.values())

    def find_first_conflict(self):
        # Scan paths to find if an agent reaches a locked door/vent without the activation time satisfied
        for species, path in self.paths.items():
            for state in path:
                if is_door_blocked(state.position, state.time, self.cooperative_events):
                    return CooperativeLockConflict(species, state.position, state.time)
        return None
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

### Momentum Transfer Tensors

To maintain high kinetic flow, velocity vectors are preserved and transformed when shifting between locomotion states using state projection tensors:
$$\vec{v}_{\text{post}} = \mathbf{T}_{A \to B} \vec{v}_{\text{pre}} + \vec{v}_{\text{boost}}$$

#### 1. Aquatic Ejection (Water-to-Air Phase Transition)
When the **Bathynaut** swims at high speed and exits the surface of a body of water, its fluid velocity vector $\vec{v}_{\text{water}}$ is directly transferred to the airborne state:
$$\mathbf{T}_{\text{hydro} \to \text{aero}} = (1 - C_{\text{surface}}) \mathbf{I}$$
where $C_{\text{surface}} = 0.08$ is a scalar representing the instantaneous surface tension drag coefficient. This allows the player to launch themselves over obstacles by building momentum underwater.

#### 2. Conservation of Gliding Momentum (Glide-to-Slide Transition)
When the **Pterovelum** lands on a downward slope at velocity $\vec{v}_{\text{glide}}$, the vertical speed is projected onto the slope tangent rather than zeroed out, converting the glide into a high-speed ground slide:
$$\mathbf{T}_{\text{glide} \to \text{slide}} = \mathbf{I} - \hat{n}_{\text{slope}} \hat{n}_{\text{slope}}^T$$
where $\hat{n}_{\text{slope}}$ is the slope normal. If the slope angle exceeds a critical threshold ($\theta_{\text{slope}} > 15^\circ$), sliding friction is scaled down to $\mu_{\text{slide}} = 0.02$, conserving kinetic energy.

#### 3. Pendulum Release (Swing-to-Jump Transition)
When the **Glossa-Raptor** releases its grapple tongue during a swing, the centrifugal momentum is fully retained:
$$\mathbf{T}_{\text{swing} \to \text{jump}} = \mathbf{I}$$
$$\vec{v}_{\text{boost}} = \dot{L}_{\text{tongue}} \hat{u}_{\text{cable}} + \vec{v}_{\text{kick}}$$
where $\dot{L}_{\text{tongue}}$ is the linear tongue contraction rate, $\hat{u}_{\text{cable}}$ is the unit cable direction vector, and $\vec{v}_{\text{kick}}$ is an additional forward velocity impulse granted if released within the lowest $10\%$ of the swing arc.

---

### Optimization-Based Locomotion Control Formulation

Rather than utilizing a standard character controller script, locomotion in *Drizzlet* is formulated as a Model Predictive Control (MPC) problem coupled with Nonlinear Control Barrier Functions (CBFs) to ensure dynamic adherence to asymmetric surface geometries and physical limits. The controller solves an optimization problem at 120Hz.

#### Control System Model
The dynamics of the active species are represented as a control-affine system:
$$\dot{\vec{x}} = f(\vec{x}) + g(\vec{x})\vec{u}$$
where $\vec{x} \in \mathbb{R}^{12}$ represents the state vector (position $\vec{p}$, velocity $\vec{v}$, orientation quaternion $\vec{q}$, and angular velocity $\vec{\omega}$), and $\vec{u} \in \mathbb{R}^6$ represents the control input vector (forces and torques).

#### Quadratic Program Formulation
The optimal control forces $\vec{u}^*$ are obtained by solving the following Quadratic Program (QP):
$$\vec{u}^* = \arg\min_{\vec{u}} \left( \frac{1}{2} \|\vec{u} - \vec{u}_{\text{user}}\|_{\mathbf{H}}^2 + \sigma \|\vec{s}\|^2 \right)$$
subject to:
1.  **Friction Cone Constraints:** To prevent slipping during wall-running or climbing:
    $$\|\mathbf{P}_{\text{tangent}} \vec{F}_{\text{contact}}\| \le \mu_s \left( \vec{F}_{\text{contact}} \cdot \hat{n}_{\text{surface}} + F_{\text{adhesion}} \right)$$
    where $F_{\text{adhesion}}$ is non-zero only for the Adhesipod (governed by the JKR model) and Scolopendrid.
2.  **Safety Control Barrier Function (CBF):** To guarantee that the player cannot clip through geography or violate physical velocity limits:
    $$\nabla h_i(\vec{x}) \cdot \left( f(\vec{x}) + g(\vec{x})\vec{u} \right) \ge -\gamma_i h_i(\vec{x})^3$$
    where $h_i(\vec{x}) \ge 0$ defines the safe state envelope (e.g. distance to wall boundaries, minimum joint angles, or maximum stall margin for the Pterovelum).
3.  **Actuator Saturation Limits:**
    $$\vec{u}_{\text{min}} \le \vec{u} \le \vec{u}_{\text{max}}$$

This optimization-based formulation replaces traditional heuristic-based character controllers, ensuring unified physical consistency across all 8 distinct locomotion archetypes.

---

## 4. Conclusion and Synthesis

The dynamic interaction between **Asymmetric Alien Locomotion Systems** and the **Procedural Level Generator** forms the mechanical heart of *Drizzlet*. By ensuring every generation seed is processed through a cooperative Multi-Agent Conflict-Based Search (LC-MAPF-CBS) validation check, the game guarantees that levels are completely traversable for all chosen species.

This design establishes a flexible and mathematically rigorous codebase, allowing new alien species to be integrated by simply defining their physical constraints and capabilities, updating the low-level A* state-lattice solvers, and expanding the dynamic environmental feature spawner rules.
