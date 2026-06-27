# Drizzlet: Combat, Interactables, and Survival Systems Design Document
**Document Reference:** DD-CSS-001  
**Status:** APPROVED (System Specifications Expansion)  
**Target Architecture:** Unity / custom 2D Physics Engine (Fixed-update cycle, ECS/OOP hybrid)

---

## 1. Executive Summary & Design Philosophy
*Drizzlet* is a systemic 2D survival action-platformer set in a hyper-reactive, rain-drenched ecosystem. The game emphasizes emergent, physics-driven interactions, ecological simulation, and punishing cyclical survival loops. 

### Core Design Pillars
1. **Physical Materiality:** Every entity, item, and hazard occupies a rigid body state. Combat is not calculated via abstract hitboxes and static damage values; it is determined by kinetic energy, surface friction, angle of attack, and soft-body deformation.
2. **Ecological Coherence:** Creatures behave according to biological needs (hunger, fear, territoriality, weather avoidance). The player is not the center of the universe, but another organism occupying a mid-tier niche in the food web.
3. **Sensory-Driven Gameplay:** Information is conveyed through diegetic and dielectric cues—audio cues, light emissions, character animation postures, and screen-space weather effects—rather than traditional HUD overlays.

---

## 2. Physiology-Based Sensory Interfaces & Dielectric Indicators
Traditional head-up displays (HUDs) are entirely omitted from *Drizzlet*. The state of the player and other organisms is read directly from their physiological and electrical interactions with the environment.

### 2.1 Biological Permittivity & Moisture-Dependent Conductivity
A creature's skin, membrane, and outer lipid layers act as a dynamic dielectric capacitor. Because water has a high relative permittivity ($\epsilon_{H2O} \approx 80$) compared to dry epidermal keratin ($\epsilon_{dry} \approx 2.5$) and air ($\epsilon_{air} \approx 1$), the bulk relative permittivity $\epsilon_r$ of the organism's outer boundary is modeled as a function of its volumetric moisture fraction $\theta_w \in [0, 1]$:
$$\epsilon_r(\theta_w) = \theta_w \cdot \epsilon_{H2O} + (1 - \theta_w) \cdot \epsilon_{dry}$$

The electrical conductivity of the skin ($\sigma_s$, in Siemens per meter) increases exponentially as moisture and metabolic electrolytes accumulate on the surface:
$$\sigma_s = \sigma_0 \cdot e^{\beta_w \cdot \theta_w} + \sigma_{ion}$$
Where:
*   $\sigma_0$ is the baseline dry skin conductivity ($10^{-6} \text{ S/m}$).
*   $\beta_w \approx 4.5$ is the moisture sensitivity constant.
*   $\sigma_{ion}$ is the ionic conductivity contributed by sweat/exudate, directly proportional to metabolic activity and muscle fatigue: $\sigma_{ion} = \kappa \cdot \int (P_{activity} - P_{rest}) dt$.

### 2.2 Electrostatic Accumulation & Dielectric Breakdown
As a creature moves, friction against dry wind or foliage generates static charge $Q$. The accumulation of charge follows:
$$\frac{dQ}{dt} = I_{friction} - \sigma_s \cdot \oint_{surface} \vec{E} \cdot d\vec{A}$$
Where $\vec{E}$ is the electric field at the skin boundary.
*   **Static Insulator State (Dry):** When $\theta_w < 0.15$, the low skin conductivity prevents charge from dissipating. The creature accumulates a high static potential $V = Q/C$. When this potential exceeds the dielectric breakdown threshold of the surrounding air layer ($E_{crit}$), micro-discharges occur:
    $$E_{crit} = E_0 \cdot \left(1 - \theta_w \cdot 0.85\right)$$
    Where $E_0 = 3 \times 10^6 \text{ V/m}$. These micro-discharges appear as visual sparks (coronal glow) and generate acoustic snaps that alert predators.
*   **Conductor State (Wet):** When $\theta_w \ge 0.50$, the high surface conductivity $\sigma_s$ instantly dissipates static charges. However, it renders the creature highly vulnerable to external electric strikes, as currents bypass the protective skin resistance and run through internal vascular paths, multiplying stun durations.

### 2.3 Bioluminescent Membrane Readout (Diegetic UI)
The player character possesses bioluminescent skin channels whose light output $I_{light}$ is coupled to their dielectric loss tangent $\tan\delta$ and core metabolic status:
$$\tan\delta = \frac{\sigma_s}{\omega \cdot \epsilon_0 \cdot \epsilon_r}$$
Where $\omega$ is the internal bio-electric oscillation frequency ($\approx 200 \text{ Hz}$).
*   **Stamina/Fatigue:** Low loss tangent (high hydration, low lactic acid) results in a steady, calming cyan glow.
*   **Acid/Toxicity:** Chemical absorption of toxins shifts the emission wavelength toward yellow-green: $\lambda_{emit} = \lambda_0 + \Delta \lambda_{tox} \cdot P_c$.
*   **Low Health/Shock:** Internal blood pressure loss decreases cellular ATP, causing the luminescence to sputter and fade:
    $$I_{light}(t) = I_{max} \cdot \left(\frac{P_{blood}}{P_{nominal}}\right) \cdot \sin^2\left(\phi(t)\right)$$

---

## 3. Viscoelastic Soft-Body Damage, Hemorrhage, and Skeletal Stress
Instead of hitboxes subtracting flat health points, damage in *Drizzlet* simulates material deformation, fluid mechanics, and structural failure.

### 3.1 Viscoelastic Tissue Deformation
Soft tissues (skin, fat, muscle) are simulated as a Kelvin-Voigt viscoelastic material. The mechanical stress $\sigma(t)$ in response to impact strain $\epsilon(t)$ is:
$$\sigma(t) = E_{elastic} \cdot \epsilon(t) + \eta_{viscous} \cdot \frac{d\epsilon}{dt}$$
Where:
*   $E_{elastic}$ is the elastic Young's Modulus of the hit tissue (e.g., Muscle $\approx 100 \text{ kPa}$, Skin $\approx 1.2 \text{ MPa}$).
*   $\eta_{viscous}$ is the tissue viscosity ($10-50 \text{ kPa}\cdot\text{s}$).

If the localized stress exceeds the ultimate tensile strength of the tissue ($\sigma(t) > \sigma_{UTS}$), a permanent tear occurs, spawning a bleeding wound.

```mermaid
flowchart TD
    A[Kinetic Impact] --> B[Calculate Strain & Stress]
    B --> C{Stress > Yield Strength?}
    C -->|No| D[Elastic Recovery / Bruising]
    C -->|Yes| E[Plastic Deformation / Tissue Tearing]
    E --> F[Calculate Wound Area]
    F --> G[Hemorrhage Rate Calculation]
    G --> H[Systemic Oxygen Depletion]
    H --> I[Motor Power Loss & Collapse]
```

### 3.2 Ballistic Penetration & Cavitation
Projectiles (spears, teeth, spikes) that impact the body create a permanent cavity volume ($V_{cavity}$) and temporary cavitation. The penetration depth $z_{pen}$ is computed by integrating the deceleration force:
$$m_p \frac{dv_p}{dt} = -A_p(z) \cdot \left( \frac{1}{2} C_d \rho_{tissue} v_p^2 + \sigma_{yield} \right)$$
Where:
*   $A_p(z)$ is the cross-sectional area of the projectile.
*   $C_d$ is the drag coefficient of the projectile in tissue.
*   $\sigma_{yield}$ is the dynamic yield strength of the muscle layer.

The permanent cavity volume is:
$$V_{cavity} = \int_{0}^{z_{pen}} A_p(z) dz$$
This volume directly dictates the initial wound area $A_{wound}$ used for hemorrhage calculations.

### 3.3 Hemorrhage Dynamics & Systemic Shock
Blood flow rate out of the body ($\Phi_b$, in $\text{m}^3\text{/s}$) is modeled using Torricelli's law modified for blood viscosity and blood pressure:
$$\Phi_b(t) = C_{discharge} \cdot A_{wound}(t) \cdot \sqrt{\frac{2(P_{arterial} - P_{ambient})}{\rho_{blood}}}$$
Where:
*   $P_{arterial}$ is the system's blood pressure, which decreases as blood volume $V_{blood}$ drops:
    $$P_{arterial}(t) = P_{base} \cdot \left(\frac{V_{blood}(t)}{V_{nominal}}\right)^\gamma$$
*   If $V_{blood}(t) < 0.70 \cdot V_{nominal}$, the organism enters hypovolemic shock: all motor forces are scaled by a fatigue multiplier $\psi_{shock} \to 0$, switching the rigid body to a semi-ragdoll state.

### 3.4 Skeletal Stress & Fracture Mechanics
Skeletal elements are modeled as rigid beams. Heavy impacts (e.g., falling from heights, strikes from massive creatures) generate bending moments and shear stresses. The stress $\sigma_b$ on a skeletal bone of radius $r$ under a bending torque $M$ is:
$$\sigma_b = \frac{M \cdot r}{I_{area}}$$
Where $I_{area} = \frac{\pi}{4} r^4$ is the area moment of inertia.
If $\sigma_b > \sigma_{fracture}$ (where $\sigma_{fracture} \approx 120 \text{ MPa}$ for bone), a fracture event occurs:
1. The bone joint loses all motor torques ($\tau_{motor} = 0$).
2. The limb colliders are detached from the muscles and undergo free joint rotation.
3. Every movement attempt of the fractured limb triggers severe systemic pain, generating an electrical feedback peak that instantly depletes stamina and triggers muscle spasms.

---

## 4. Advanced Physics-Based Traversal & Tactical Projectiles

### 4.1 Resonant Piezoelectric Harpoon
Replaces bone and electric spears. The harpoon utilizes a lead zirconate titanate (PZT) crystal stack housed behind a tungsten penetrator tip.

*   **Piezo-Electric Ignition:** Upon impact, the rapid deceleration of the harpoon generates a high mechanical stress pulse $\sigma_{stress}(t)$ in the crystal stack:
    $$D_3 = d_{33} \cdot \sigma_{stress}(t)$$
    Where $d_{33} \approx 320 \times 10^{-12} \text{ C/N}$ is the piezoelectric longitudinal strain coefficient. The accumulated charge generates an open-circuit voltage:
    $$V_{oc} = g_{33} \cdot \sigma_{stress}(t) \cdot t_{stack}$$
    Where $g_{33} \approx 25 \times 10^{-3} \text{ V}\cdot\text{m/N}$ and $t_{stack}$ is the thickness of the stack. This generates a peak voltage exceeding $8 \text{ kV}$.
*   **Dielectric breakdown conduction:**
    *   **Dry Targets:** The electric potential creates a local surface spark, scorching the scales ($2.0 \text{ HP}$ burn damage) but causing minimal internal muscular stun due to skin insulation.
    *   **Wet Targets ($\theta_w \ge 0.40$):** The voltage causes dielectric breakdown of the moisture layer, discharging a current of $I = V_{oc} / R_{body}$ ($R_{body} \approx 200\ \Omega$) directly through the heart/muscular joints, resulting in immediate systemic paralysis (stun duration $\approx 5.0 \text{ seconds}$) and conduction chaining to adjacent wet entities within $3.0\text{ m}$.

```
                 [ Tungsten Tip ]
                        │
             [ Piezoelectric PZT Stack ] ─── Mechanical Stress to 8kV conversion
                        │
          [ Electrode / Copper Core ]
          /                         \
    [ Dry Target ]             [ Wet Target ]
   Surface Scorch            Vascular Discharge
(Minimal Muscle Stun)       (5s Systemic Paralysis)
```

### 4.2 Verlet Chain Grappling Line
A specialized traversal tool consisting of an organic micro-filament rope.

*   **Verlet Integration Solver:** The grappling line is simulated as $N$ connected particles ($N = 24$), each updated via:
    $$\vec{x}_i(t + \Delta t) = \vec{x}_i(t) + \alpha \left( \vec{x}_i(t) - \vec{x}_i(t - \Delta t) \right) + \vec{a}_{ext} \cdot \Delta t^2$$
    Where:
    *   $\alpha = 0.985$ is the atmospheric damping coefficient.
    *   $\vec{a}_{ext} = \vec{g} + \vec{w}_{wind} + \vec{f}_{drag}$ represents external accelerations.
*   **Tensile Limit & Snapping:** The rope behaves as a non-linear elastic spring. The tension force $T_i$ between particles is:
    $$T_i = k_{rope} \cdot \left( \frac{L_i - L_0}{L_0} \right)^2$$
    Where $k_{rope} = 1500 \text{ N/m}$. If the local tension $T_i$ exceeds the ultimate tensile capacity $T_{max} = 950 \text{ N}$, the link snaps, releasing elastic energy:
    $$\vec{a}_{snap} = \frac{T_i}{m_{part}} \hat{u}_{link}$$
    Which accelerates the snapped ends rapidly, dealing kinetic strike damage to any nearby entity hit by the whipping tail.
*   **Surface Anchorage:** The grappling hook uses shear friction to anchor. If thrown at a low angle $\phi$ against a hard crystalline surface with friction coefficient $\mu_s < \tan(\phi)$, the hook slips off. It must be aimed at organic materials (moss, wood, soil) where $\mu_s \to \infty$.

### 4.3 Colloidal Aerosol Spore Pods
Replaces standard spore bombs. The pod contains a suspension of volatile fungal spores inside a fragile silicate shell.

*   **Fluid Diffusion Dynamics:** Upon impact, the shell ruptures, dispersing the spores. The propagation of the spore concentration $C(\vec{x}, t)$ is governed by the advection-diffusion-clearing equation:
    $$\frac{\partial C}{\partial t} = \nabla \cdot \left( D_{spore} \nabla C \right) - \vec{u}_{wind} \cdot \nabla C - \lambda_{rain} \cdot R_{rain} \cdot C$$
    Where:
    *   $D_{spore} \approx 0.12 \text{ m}^2\text{s}$ is the spore diffusion rate in air.
    *   $\vec{u}_{wind}$ is the dynamic wind velocity vector.
    *   $\lambda_{rain} \approx 0.05 \text{ s}^{-1}$ is the rain wash scrub rate, and $R_{rain}$ is the current rainfall intensity ($0 \text{ to } 10$).
*   **Visual Occlusion:** The spore cloud acts as a scattering medium. AI visibility raycasts passing through the cloud are attenuated by:
    $$I_{vision} = I_0 \cdot e^{-\kappa_{scatter} \int C(\vec{x}) dx}$$
    If $I_{vision} < 0.10 \cdot I_0$, the AI loses target tracking, dropping aggro and initiating a disoriented search state.
*   **Aerosol Ignition:** The spores contain high concentrations of organic phosphorus. If an ignition source (e.g., Piezoelectric Harpoon discharge, fire) enters a zone where $C(\vec{x}, t) > C_{lower\_flammability\_limit}$, a rapid thermobaric deflagration is triggered, generating a pressure wave $P_{wave}$ and dealing severe thermal damage.

### 4.4 Bioluminescent Waveguide Pods
Optical seed pods that act as directional waveguides.

*   **Total Internal Reflection:** The pod structure consists of a high-index core ($n_{core} = 1.45$) wrapped in a low-index skin ($n_{cladding} = 1.33$). Light emitted by internal chemical reactions is guided along the pod's length and projected out of the tip as a focused $30^\circ$ cone, minimizing ambient scattering in heavy fog.
*   **Luciferin-Luciferase Decay:** The bioluminescence rate depends on moisture and oxygen concentrations:
    $$\frac{d[Luciferin]}{dt} = -k_{chem} \cdot [Luciferin] \cdot [O_2] \cdot \theta_w^2$$
    If the pod is fully dried out ($\theta_w < 0.05$), light output drops to zero. If submerged, the reagents wash out, killing the pod in $10 \text{ seconds}$.
*   **Fauna Manipulation:** The directed light beam operates at $\lambda = 480 \text{ nm}$ (deep blue).
    *   **Photophobic Repulsion:** Deep-dwelling organisms (e.g., Cinder-Crawlers) suffer retinal stress under this wavelength, prompting a steering force vector away from the beam axis.
    *   **Phototactic Luring:** Small airborne and aquatic prey organisms execute a steering force toward the light cone, allowing players to direct food resources toward specific traps.

### 4.5 Acoustic Waveguide Locators
A fungal resonance chamber that emits directional ultrasonic waves.

*   **Impedance-Matched Sonar:** The locator acts as an acoustic transducer, matching the impedance of water and air to minimize echo reflection at boundaries. The emitted pressure wave $p(r, t)$ is modeled as:
    $$p(r, t) = \frac{p_0}{r} \cdot e^{-\alpha_{attn} \cdot r} \cdot \cos\left(2\pi f_{sonar} \left(t - \frac{r}{v_{sound}}\right)\right)$$
    Where $f_{sonar} = 40 \text{ kHz}$ and $v_{sound}$ depends on the medium (Air $\approx 343 \text{ m/s}$, Water $\approx 1480 \text{ m/s}$).
*   **Dynamic Sound Field Reconstruction:** The game engine traces rays from the emitter. Echoes returning from obstacles are converted into a visual high-contrast spatial map on the screen-space shader, highlighting solid surfaces and movement vectors through opaque mud or absolute darkness.
*   **Frequency Disorientation:**
    *   *High-Frequency Mode:* Tuned to $65 \text{ kHz}$. Interferes with the sensory organs of echolocating predators, inducing a state of absolute sensory overload. The predator’s pathfinding AI is disabled, causing it to fall limp or thrash wildly.

---

## 5. Flora & Fungal Biophysics (Dynamic Hazards)

### 5.1 Carnivorous Maw-Ferns & Snap-Grasps
Terrestrial flora that utilize rapid hydraulic pressure changes to trap prey.

*   **Turgor Pressure Collapse:** The trapping mechanism is powered by a high-velocity fluid flow between cell layers. When the trigger hairs detect a mechanical vibration (impulse $J > 0.4 \text{ Ns}$), stretch-activated ion channels open, releasing calcium ions. This triggers a sudden collapse of turgor pressure $P_{turgor}$ in the outer hinge cells:
    $$\frac{dP_{turgor}}{dt} = -K_{leak} \cdot (P_{turgor} - P_{osmotic})$$
*   **Elastic Snap Action:** The drop in pressure causes the leaves to snap from a concave to a convex shape in less than $0.05 \text{ seconds}$ (50ms). The closing kinetic energy is:
    $$E_{snap} = \frac{1}{2} K_{spring} \cdot \Delta x^2$$
    This applies a containment force of $350 \text{ N}$, clamping a physical capsule collider around the target.
*   **Crush and Digestion:** The plant secretes a mixture of hydrochloric acid and proteolytic enzymes. The digestion rate scales with target moisture content:
    $$\frac{dHP_{target}}{dt} = -D_{acid} \cdot \sigma_{s, target}$$

### 5.2 Gas-Releasing Puff-Caps
Fungal bulbs that release toxic aerosol clouds upon mechanical failure.

*   **Impulse-Triggered Rupture:** The cap is modeled as an elastic spherical shell under internal pressure $P_{int} = 150 \text{ kPa}$. The mechanical stress on the shell wall of thickness $t_s$ is:
    $$\sigma_{shell} = \frac{P_{int} \cdot r_{cap}}{2 t_s}$$
    When an external impact (player landing, spear strike) applies a localized stress $\sigma_{ext}$ such that $\sigma_{shell} + \sigma_{ext} > \sigma_{fracture\_fungal}$, the shell ruptures instantly.
*   **Aerosol Expansion Cellular Automata:** The gas spread is computed on a grid using an advection-diffusion approximation:
    $$A(i, j)^{t+1} = A(i, j)^t + D \cdot \left( A(i+1, j)^t + A(i-1, j)^t + A(i, j+1)^t + A(i, j-1)^t - 4A(i, j)^t \right) - \lambda_{wash} \cdot I_{rain} \cdot A(i, j)^t$$
    Heavy precipitation ($I_{rain} > 8$) washes the gas out of the atmosphere within $1.5 \text{ seconds}$, making surface gas hazards trivial during storms but extremely lethal in underground caverns.

### 5.3 Bouncy Spring-Moss
A highly elastic bryophyte that converts kinetic energy into potential energy.

*   **Non-Linear Restitution:** Spring-Moss behaves as a compressed-air spring. Unlike typical materials that dissipate energy (restitution coefficient $e < 1$), Spring-Moss utilizes muscular-like cell wall contractions triggered by sudden compression to actively release stored chemical energy. The effective restitution coefficient is velocity-dependent:
    $$e(v_{in}) = e_0 + \eta_{cell} \cdot e^{-\lambda_{velocity} \cdot v_{in}}$$
    Where $e_0 = 1.25$ and $\eta_{cell} = 0.40$. This allows low-velocity falls to be boosted significantly, while high-velocity impacts are safely absorbed without triggering skeletal joint stress:
    $$\text{If } v_{in} > 15 \text{ m/s} \implies e(v_{in}) \to 0.20 \quad (\text{Dissipation Mode})$$
*   **Muscular-Spring Contraction:** Upon compression, the plant contracts and holds its state for a minimum of $0.1 \text{ seconds}$ before expanding, allowing the player to pre-align their launch vector.

### 5.4 Bramble-Whiplash
Hanging elastic vines covered in bio-synthetic needles.

*   **Tension-Activated Snap:** The vine acts as a segmented spring. Passing through at a speed $v > 1.2 \text{ m/s}$ triggers a friction latch. The vine is pulled along with the player, storing elastic potential energy:
    $$E_{elastic} = \frac{1}{2} k_{vine} \cdot x_{stretch}^2$$
*   **Whiplash Return:** Once the stretch limit is reached, the latch slips. The vine whips back toward its equilibrium state. The collision velocity of the whip tip is:
    $$v_{whip} = x_{stretch} \cdot \sqrt{\frac{k_{vine}}{m_{segment}}}$$
    Upon collision with the player, the sharp needles easily penetrate the skin, delivering a concentrated dose of neurotoxic acid directly into the blood stream.

---

## 6. Thermodynamic Metabolism and Osmoregulatory Cycle Engine
Survival is dictated by biological thermodynamics. The player must balance thermal energy, metabolic fuel consumption, and osmotic balance.

```
                      [METABOLIC ENGINE]
                              │
         ┌────────────────────┼────────────────────┐
         ▼                    ▼                    ▼
   [Thermal Balance]   [Calorie Oxidation]  [Osmotic Balance]
    T_core dynamics     Fuel consumption     Hydration status
   Convective Cooling   BMR * Exertion * T     Osmotic Pressure
```

### 6.1 Calorie Oxidation and Metabolic Rates
The consumption of calories ($C$, in Joules) is governed by metabolic rate equations that depend on target core temperature ($T_{core}$) and mechanical exertion:
$$\frac{dC}{dt} = -\text{BMR} \cdot f(T_{core}) \cdot \left( 1 + \chi_{exertion} \cdot P_{mechanical} \right)$$
Where:
*   $\text{BMR}$ is the basal metabolic rate ($1.2 \text{ W}$).
*   $P_{mechanical}$ is the instantaneous mechanical power output of the movement controllers (jumping, climbing, running).
*   $\chi_{exertion} \approx 3.5 \text{ W}^{-1}$ is the efficiency multiplier.
*   $f(T_{core})$ is a temperature coefficient modeling the physiological cost of thermoregulation:
    $$f(T_{core}) = 1.0 + \psi_{shiver} \cdot \max(0, T_{optimal} - T_{core})^2 + \psi_{sweat} \cdot \max(0, T_{core} - T_{optimal})$$
    Where $T_{optimal} = 37.5^\circ\text{C}$. Shivering in cold rain multiplies calorie expenditure up to $5.5\times$ base levels.

### 6.2 Osmotic Pressure & Cell Hydration Dynamics
Cellular hydration $\theta_{cell}$ is regulated by osmotic pressure differentials between intracellular and extracellular fluids. The rate of water exchange across cellular membranes is:
$$\frac{d\theta_{cell}}{dt} = K_{membrane} \cdot A_{membrane} \cdot \left( \Pi_{internal} - \Pi_{external} \right)$$
Where $\Pi$ is the osmotic pressure:
$$\Pi = R \cdot T_{core} \cdot \sum C_{solute}$$
*   **Dehydration Effect:** In dry regions or seasons, evaporation drains extracellular water, increasing extracellular solute concentration ($C_{solute, external}$). This drives water out of the cells ($\Pi_{internal} < \Pi_{external}$), causing cell shrinkage.
*   **Gameplay Consequences:**
    *   Muscle torque output $\tau_{max}$ scales linearly with cellular hydration: $\tau_{max} = \tau_0 \cdot \left(\theta_{cell}/\theta_{nominal}\right)$.
    *   If $\theta_{cell} < 0.65$, the creature suffers cramps (temporary locking of movement inputs).

### 6.3 Thermoregulation & Environmental Heat Exchange
The core temperature of the organism ($T_{core}$) is simulated in real time using a heat balance equation:
$$M_{body} \cdot C_{p, tissue} \cdot \frac{dT_{core}}{dt} = \dot{Q}_{met} - \dot{Q}_{conv} - \dot{Q}_{evap} - \dot{Q}_{conduct}$$
Where:
*   $C_{p, tissue} \approx 3.5 \text{ kJ/(kg}\cdot^\circ\text{C)}$ is the specific heat capacity of biological tissue.
*   $\dot{Q}_{met}$ is the internal heat generated by calorie oxidation (including shivering).
*   $\dot{Q}_{conduct}$ is conduction through direct contact with cold surfaces.
*   $\dot{Q}_{evap}$ is evaporative cooling, which drops to zero in high humidity (rain storms) but dominates during dry spells.
*   $\dot{Q}_{conv}$ is convective cooling from rain and wind, modeled via the Nusselt number ($Nu$):
    $$\dot{Q}_{conv} = h_c \cdot A_{skin} \cdot (T_{core} - T_{ambient})$$
    The heat transfer coefficient $h_c$ is heavily dependent on wind velocity $v_{wind}$ and rain rate $I_{rain}$:
    $$h_c = 10.45 - v_{wind} + 10 \cdot \sqrt{v_{wind}} + \xi_{rain} \cdot I_{rain}$$
    Under torrential rain, $h_c$ spikes from a baseline of $8.5$ to over $95.0 \text{ W/(m}^2\cdot^\circ\text{C)}$, rapidly driving $T_{core}$ down toward the hypothermic threshold of $28.0^\circ\text{C}$ unless the player seeks shelter or stands near thermal vents.

### 6.4 Metabolic Starvation and Lactic Acid Accumulation
If calorie reserves reach absolute zero ($C(t) = 0$), the organism can no longer fuel aerobic respiration. The cells switch to anaerobic metabolism, leading to a build-up of lactic acid ($L_a$):
$$\frac{dL_a}{dt} = \beta_{anaerobic} \cdot P_{mechanical} - K_{buffer} \cdot \theta_{cell}$$
*   Lactic acid build-up acts as a direct inhibitor of muscle contraction. The maximum force output of the skeletal limbs is scaled by:
    $$F_{motor} = F_0 \cdot e^{-\lambda_L \cdot L_a}$$
*   At $L_a > L_{crit}$, the organism suffers lactic acidosis, causing cardiac arrhythmia and progressive cellular death ($0.1 \text{ HP/s}$).

### 6.5 Shelters, Sealing Protocols, and Starved Cycle Serialization
Shelters are geological vaults lined with thick concrete and active geothermal vents that serve as the only viable biological interface for cycle progression and game state serialization.

*   **Chamber Sealing & Physics Isolation:**
    1. The player pulls the mechanical trigger joint inside the shelter.
    2. Heavy steel doors close, locking in place with high-strength spring joints.
    3. The shelter chamber's colliders change their collision layer matrix, ignoring all global fluid physics updates, water table rises, and external predator raycasts.
*   **Geothermal Stabilization:** Once sealed, the internal temperature is stabilized at $38.0^\circ\text{C}$ by geothermal vents, neutralizing convection cooling and restoring $T_{core}$ to nominal levels.
*   **Attunement Integration (Karma System):** The shelter scans the player's biological frequency. If the player possesses sufficient calorie stores ($C > 0.70 \cdot C_{max}$), the attunement level increases.
*   **Starved Cycle Logic:** If the player hibernates with $C < 0.70 \cdot C_{max}$:
    *   The game is successfully serialized, but the player begins the next cycle in a **Starved State**:
        1. Calorie level is initialized to $0$.
        2. Lactic acid is set to $0.5 \cdot L_{crit}$, causing permanent muscle weakness and movement stutter.
        3. If the player fails to reach another shelter with at least $1.0 \cdot C_{max}$ in the subsequent cycle, the attunement level is reset to Tier 1, and the save state is corrupted, forcing a regeneration loop.

---

## 7. Technical Specifications & Implementation Constraints

### 7.1 Deterministic Timesteps & Solver Substepping
To prevent thin spears or fast-moving vines from tunneling through dynamic collision meshes, the physics engine operates on a strict fixed timestep:
$$\Delta t_{fixed} = 0.02 \text{ s} \quad (50 \text{ Hz})$$
When relative velocity between two colliding bodies exceeds $25 \text{ m/s}$ (e.g., Harpoon strikes), the contact solver initiates substepping:
$$\Delta t_{sub} = \frac{\Delta t_{fixed}}{N_{sub}} \quad \text{where } N_{sub} = \max\left(1, \text{ceil}\left(\frac{v_{rel}}{5.0}\right)\right)$$

### 7.2 Shaders & Dielectric Rendering
To render the dielectric indicators dynamically on the player's character mesh:
*   A custom HLSL fragment shader computes the surface glow based on permittivity and electrical charge:
    ```hlsl
    float4 frag(v2f i) : SV_Target {
        float4 baseColor = tex2D(_MainTex, i.uv);
        // Volumetric moisture changes the index of refraction
        float refractiveIndex = lerp(1.33, 1.55, _MoistureFraction);
        float fresnel = pow(1.0 - saturate(dot(i.normal, i.viewDir)), refractiveIndex);
        
        // Dielectric breakdown sparks
        float sparkNoise = snoise(i.uv * 100.0 + _Time.y * _Charge * 50.0);
        float sparkMask = step(0.98 - (_Charge * 0.1), sparkNoise) * step(0.15, _Charge);
        float4 sparkColor = float4(0.4, 0.7, 1.0, 1.0) * sparkMask * 10.0;
        
        // Bioluminescence channel mapping
        float4 glow = tex2D(_GlowMap, i.uv);
        float4 biolumColor = lerp(_CyanGlow, _YellowGlow, _Toxicity);
        biolumColor *= sin(_Time.y * 3.14 * lerp(1.0, 8.0, _Fatigue)) * 0.5 + 0.5;
        
        return baseColor + (fresnel * _ReflectionTint) + sparkColor + (glow * biolumColor * _ATPLevel);
    }
    ```

### 7.3 Save State Schema (JSON Serialization)
Shelters serialize the exact physiological matrix of the player:
```json
{
  "cycle_metadata": {
    "cycle_number": 104,
    "season": "TheTorrent",
    "elapsed_seconds": 600.0
  },
  "physiological_state": {
    "calories_joules": 284000.0,
    "hydration_volumetric_fraction": 0.85,
    "cellular_hydration": 0.92,
    "core_temperature_celsius": 37.6,
    "lactic_acid_concentration": 0.04,
    "blood_volume_liters": 2.2,
    "toxicity_index": 0.0
  },
  "attunement": {
    "current_tier": 4,
    "is_starved_state": false,
    "karma_shielded": true
  },
  "inventory": {
    "hand_left": {
      "item_id": "harpoon_piezoelectric",
      "charge_voltage": 8400.0
    },
    "hand_right": {
      "item_id": "spore_pod_colloidal",
      "spore_density": 1.0
    },
    "back_slot": {
      "item_id": "grapple_vine_verlet",
      "segment_count": 24
    }
  }
}
```
