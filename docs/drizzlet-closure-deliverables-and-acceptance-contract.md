# Drizzlet Development — Deliverables & Acceptance Contract

**Created:** 2026-06-26 · **Status:** LIVING DOCUMENT — estimate, not a hard spec.
**Companion to:** Drizzlet Master Game Design Document (`DESIGN_DOCUMENT.md`) and sub-docs (`docs/locomotion_level.md`, `docs/biomes.md`, `docs/ecosystem.md`, `docs/combat_systems.md`).
**Build vehicle:** JanusMaskEX autonomous code-generation factory (`/home/xnihil0zer0/AI-Data/JanusMaskEX`, the `harness/` package + config/scripts) → integrate into Drizzlet (`/home/xnihil0zer0/AI-Data/Drizzlet`).

---

## 0. Purpose, status, and how to use/update this document

This is the **acceptance contract** for the development of the *Drizzlet* project using the *JanusMaskEX* autonomous factory. It enumerates, for every roadmap item, the concrete **deliverables** (files/symbols), the **testable conditions** that prove the deliverable WORKS (phrased as pre-committed RED→GREEN oracle assertions), the **wire-up / reachability** requirement, the **operator gates** (decision files, allowlists), and a **status checkbox**.

It is parallel to the JanusMask contract system:

| JanusMask concept | This document's analogue |
|---|---|
| **Brief** (`brief_hooks_<slug>.md`) | a numbered contract block (`P0.1`, `P2.1`, …) |
| **Epic** (`epic: true`) | a contract marked **EPIC** that decomposes into child contracts |
| **Plan task / leaf** | a `T#` row under a contract, one file/one symbol |
| **Oracle** (`verification_command`, RED-before/GREEN-after) | the **Testable conditions** under each task/contract |
| **Acceptance gates** (AST · diff-fuzz · oracle · wire-up · RO-parent) | §5 (inherited by every contract) |
| **Decision file** (`state/control/decisions/<id>.json`) | the **Operator gate** field |

**Legend (status):** ☐ not started · ◐ in flight · ☑ landed+verified ·
⛔ blocked (see note) · ⊘ descoped.

---

## 1. Contract discipline

Every deliverable below obeys the JanusMask principle: **LLMs propose; pure deterministic verifiers decide; the author never grades its own exam.** 

Applied to Drizzlet's physics, biome, and combat systems, each contract's "done" is a **pre-committed oracle that is RED before the change and GREEN after**, and — for the safety and simulation-critical items — a **negative control** alongside the positive. A deliverable that only proves "code runs" without a safe-fixture-refuses companion is **vacuous** and does not satisfy this contract.

Four program-level negative-control invariants are load-bearing:
1. **QP-CBF Safe Boundary Violation:** A movement force vector driving a character toward a solid wall MUST be projected onto the tangent space via the QP solver, refusing the penetration.
2. **Viscoplastic Fission Threshold:** A Myxophage fluid volume compression below yield stress $\tau_0$ MUST NOT trigger membrane fission; the splitting must be refused.
3. **Aerodynamic Stall Margin:** A Pterovelum glider entering a stall state ($v < v_{\text{stall}}$) MUST experience immediate loss of lift coefficient ($C_L \to 0$), refusing stable glide flight.
4. **Piezoelectric Harpoon Discharge:** Striking a dry target MUST NOT trigger electric stun arcing; arcing is strictly refused unless the target's relative permittivity matches wetness boundaries.

---

## 1A. Parallelization posture (default: claude/gemini pairs, `parallel_cap: 5`)

The JanusMaskEX factory builds these contracts concurrently. The live operating point is `autowork.parallel_cap: 5` with `autowork.claude_parallel_cap: 4` (live `harness/config.yaml`), backend `workers.claude_backend: tmux`, and `synthesis.active_agents: [claude, gemini]`.

**Prerequisites:**
*   **The agy pool is enabled** — `workers.agy_pool: {enabled: true, size: 8}` to give each Gemini worker an isolated home directory.
*   **Every brief declares `files_touched`.** The per-file veto serializes any two tasks whose files overlap.
*   **Keep the dispatch frontier ≥ 4 wide.**

**Sources of Parallelism:**

| Source | Amenable contracts | Note |
|---|---|---|
| **Asymmetric Fan-out** | P1.1 to P1.4; P2.1 to P2.4 | All 8 species locomotion controllers run on disjoint files and can build concurrently after the Wave 0 math foundation lands. |
| **Biome Fan-out** | P3.1, P3.2, P3.3 | World generation, cell simulation, and weather cycles build in parallel. |
| **Physiology & Combat** | P4.1 to P4.4 | Skin shaders, homeostasis solvers, damage engines, and diegetic HUDs build in parallel. |

**Shared-contract leaves to land FIRST (serial):**
*   `P0.1 math_frameworks` (quaternions, viscoelastic tensors, fractional derivatives).
*   `P0.2 base_rigidbody_physics` (Verlet dynamics, QP-CBF solver, active ragdolls).
*   `P0.3 double_buffered_level_streamer` (chunk structure, MAPV path validation).
*   `P0.4 genome_morphology_engine` (genome parsing, skeleton DAG structure).

---

## 2. Program-level exit criteria

These are the end-to-end testable conditions that prove the Drizzlet simulation works under JanusMaskEX.

| # | Exit condition (testable) | How to test | Closes |
|---|---|---|---|
| **X1** | **Myxophage viscoplastic rolling is simulated.** | Assert that velocity $\vec{v} = 0$ when shear stress $\|\boldsymbol{\tau}\| < \tau_y$ to a tolerance of $10^{-6}$, and that the strain rate $\mathbf{D}$ scales super-linearly with stress when $\|\boldsymbol{\tau}\| \ge \tau_y$. | P1.1 |
| **X2** | **Scolopendrid metachronal gait and IK Ceiling-Walk resolves.** | Assert that the phase offset array $\psi_{ij}$ matches tripod limits ($\psi_{ij} = \pi \pm 0.05$) below velocity $v_t$, and shifts to a wave array ($\psi_{ij} = \frac{2\pi}{24} \pm 0.05$) above $v_t$. Verify Jacobian FABRIK and CCD snap limbs/antennae to ceiling normals. | P1.2 |
| **X3** | **Pterovelum unsteady aerodynamic stall loops.** | Verify that lift coefficient $C_L(\alpha_{\text{down}}) \neq C_L(\alpha_{\text{up}})$ for angle of attack $\alpha = 15^\circ$ during a pitch cycle, showing a hysteresis loop area offset $> 0.15$. | P1.3 |
| **X4** | **Adhesipod contact mechanics are directional.** | Verify that adhesion force $F_{\text{grip}} > 0$ when tension angle $\theta \to 0$ (parallel to setae), and drops to $0$ as $\theta \to \frac{\pi}{2}$ (normal to surface) using JKR and Kendall equations. | P1.4 |
| **X5** | **Saltator Muscle model and non-linear damping resolve.** | Verify CE, SE, PE forces balance during compression; assert contact normal force $F_{\text{contact}} = k x^n + \lambda x^n \dot{x}$ has no discontinuity at $x=0$. | P2.1 |
| **X6** | **WFC Column Load Buckling is structural.** | Build a vertical support column of height $L$; assert it stands if load $P < \frac{\pi^2 E I}{L^2}$; trigger a collapse if $P \ge P_{cr}$. | P3.1 |
| **X7** | **Tectonic stress carving tortuosity is organic.** | Run an A* path analysis on stress-propagated fault caves; assert path tortuosity factor $\tau > 1.4$ and width variance standard deviation $\sigma > 2.0$ tiles. | P3.1 |
| **X8** | **ISO 9613-1 sound pressure decay is molecular.** | Assert sound attenuation coefficient $\alpha_{\text{atm}}(f)$ shifts dynamically as humidity and molecular relaxation frequencies scale. | P4.2 |
| **X9** | **Gray-Scott hormone-coupled skin pattern shifts.** | Verify reaction-diffusion shader parameters $F$ and $k$ morph the patterns dynamically as Adrenaline and Cortisol concentrations scale, evaluating spatial autocorrelation anisotropy ratio and steady-state MSE drift. | P4.1 |
| **X10** | **Homeostatic metabolic rates scale with core temperature.** | Verify that all simulated metabolic rates (glucose consumption, stamina recovery, osmotic hydration, lactic accumulation) scale exactly by the Arrhenius $Q_{10}$ temperature coefficient. | P4.2 |
| **X11** | **Viscoelastic soft-tissue damage resolves differentially.** | Detonate a projectile into a tissue target; verify Kelvin-Voigt strain $\epsilon(t)$ matches inelastic cavitation deformation, and Torricelli hemorrhage rate matches arterial pressure. | P4.3 |
| **X12** | **Double-buffered level streaming is race-free.** | Verify that double-buffered memory chunk queues strictly alternate and synchronize across 1000 simulated cycles without data races, deadlocks, or leaks. | P0.3 |

---

## 3. Traceability matrix

| Design Document | Feature | Wave / Contract | Primary Deliverable | Primary Testable Condition |
| :--- | :--- | :--- | :--- | :--- |
| **[locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md)** | Math Tensors | Wave 0 / P0.1 | `drizzlet/math/viscoelastic.py` | Quaternions, fractional derivatives |
| **[locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md)** | Rigid Body PD & QP | Wave 0 / P0.2 | `drizzlet/physics/rigidbody.py` | PD controller joint torques, QP solver, CBF |
| **[locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md)** | Level Solvability | Wave 0 / P0.3 | `drizzlet/world/validation.py` | MAPV / CBS solvability verification |
| **[ecosystem.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/ecosystem.md)** | Genome & Skeletons | Wave 0 / P0.4 | `drizzlet/physiology/genome.py` | 128-bit genome parser & Skeleton DAG |
| **[locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md)** | Myxophage | Wave 1 / P1.1 | `drizzlet/locomotion/myxophage.py` | Herschel-Bulkley, Cahn-Hilliard, Ejection |
| **[locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md)** | Scolopendrid | Wave 1 / P1.2 | `drizzlet/locomotion/scolopendrid.py` | Kuramoto oscillators, Jacobian $J^+$, CCD |
| **[locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md)** | Pterovelum | Wave 1 / P1.3 | `drizzlet/locomotion/pterovelum.py` | Goman-Khrabrov separation, stall, glide |
| **[locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md)** | Adhesipod | Wave 1 / P1.4 | `drizzlet/locomotion/adhesipod.py` | JKR contact area, Kendall peeling |
| **[locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md)** | Saltator | Wave 2 / P2.1 | `drizzlet/locomotion/saltator.py` | CE/SE/PE muscle, Hunt-Crossley |
| **[locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md)** | Bathynaut | Wave 2 / P2.2 | `drizzlet/locomotion/bathynaut.py` | Jet thrust, Rayleigh-Plesset, Hydrodynamics |
| **[locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md)** | Geo-Borer | Wave 2 / P2.3 | `drizzlet/locomotion/geoborer.py` | Mohr-Coulomb limit cavity pressure |
| **[locomotion_level.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/locomotion_level.md)** | Glossa-Raptor | Wave 2 / P2.4 | `drizzlet/locomotion/glossaraptor.py` | Viscoelastic swing, Lagrangian, Release |
| **[biomes.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/biomes.md)** | Caves & Faults | Wave 3 / P3.1 | `drizzlet/world/generation/generator.py` | Cauchy stress propagation, WFC, Voronoi |
| **[biomes.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/biomes.md)** | MRMCA | Wave 3 / P3.2 | `drizzlet/world/simulation/mrmca.py` | Density balancing, heat, spore advection |
| **[biomes.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/biomes.md)** | Weather & Shelters | Wave 3 / P3.3 | `drizzlet/weather/pressure_cycle.py` | Baroclinic storm, gas grids, seal state |
| **[ecosystem.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/ecosystem.md)** | Shaders & Skin | Wave 4 / P4.1 | `drizzlet/shaders/reaction_diffusion.py` | Gray-Scott parameters vs hormones |
| **[ecosystem.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/ecosystem.md)** | Homeostasis & AI | Wave 4 / P4.2 | `drizzlet/physiology/homeostasis.py` | Glucose/Temp/Osmosis, flocking, Lotka |
| **[combat_systems.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/combat_systems.md)** | Combat & Tactics | Wave 4 / P4.3 | `drizzlet/combat/damage.py` | Kelvin-Voigt strain, Torricelli, tools, flora |
| **[combat_systems.md](file:///home/xnihil0zer0/AI-Data/Drizzlet/docs/combat_systems.md)** | Dielectric HUD | Wave 4 / P4.4 | `drizzlet/combat/hud.py` | permittivity $\epsilon_r$ and conductivity $\sigma_s$ |
| Integration | Capstone | Capstone / P-CAPSTONE | `tests/test_drizzlet_capstone.py` | End-to-end integration verification |

---

## 4. Per-contract deliverables & testable conditions

### WAVE 0 — cheap, decoupled foundations

#### P0.1 — `math_frameworks` ☐
**Gap:** Math Foundation · **working_dir:** Drizzlet · **meta_task_type:** `refactor` (allows property-based fuzzing)
**Intent:** Implement mathematical models for quaternions, viscoelasticity, fractional-order derivatives, and high-performance PRNG generators.
**Deliverables:**
*   `drizzlet/math/quaternion.py` — swing-twist ellipsoidal decomposition to prevent gimbal lock.
*   `drizzlet/math/viscoelastic.py` — Caputo fractional-order derivatives:
    $$D_t^\alpha f(t) = \frac{1}{\Gamma(1-\alpha)} \int_0^t \frac{f'(\tau)}{(t-\tau)^\alpha} d\tau$$
*   `drizzlet/math/prng.py` — MurmurHash3 and Xoshiro128** PRNG models for deterministic world seed replication.
**Tasks:**
*   T1: Quaternion swing-twist decomposition logic.
*   T2: Caputo fractional derivative solver using numerical quadrature integration.
*   T3: MurmurHash3 and Xoshiro128** pseudorandom number generators.
*   T4: Oracle (`tests/math/test_viscoelastic_framework.py`).
**Testable conditions (RED→GREEN):**
*   Verify swing-twist extraction isolates yaw/pitch/roll without gimbal lock.
*   Verify Caputo solver matches analytical values for $f(t) = t^2$ to tolerance $10^{-5}$.
*   Verify Xoshiro128** and MurmurHash3 generate bit-identical output values matching C-reference specifications given matching seeds.
**Operator gate:** Auto-approve allowed.

#### P0.2 — `base_rigidbody_physics` ☐
**Gap:** Physics Core · **working_dir:** Drizzlet · **meta_task_type:** `state_machine`
**Intent:** Implement base rigid-body physics, Verlet integration, substepping, active ragdoll PD loops, skeletal torque limits, and the Quadratic Program (QP) optimization-based Model Predictive Control (MPC) joint force solver with Control Barrier Functions (CBFs).
**Deliverables:**
*   `drizzlet/physics/rigidbody.py` — Verlet integration particle loop.
*   `drizzlet/physics/active_ragdoll.py` — PD controller joint torque equations:
    $$\tau = K_p(\theta_d - \theta) - K_d \omega$$
*   `drizzlet/physics/qp_solver.py` — Quadratic Program MPC constraint solver with friction cones and Control Barrier Functions (CBFs):
    $$h(\mathbf{x}) \ge 0 \implies \dot{h}(\mathbf{x}) \ge -\gamma h(\mathbf{x})$$
**Tasks:**
*   T1: Verlet particle solver with substepping.
*   T2: Joint torque PD controller with muscular fatigue limits.
*   T3: MPC-QP optimizer and CBF safe projection boundary algorithm.
*   T4: Oracle (`tests/physics/test_ragdoll_solver.py`).
**Testable conditions (RED→GREEN):**
*   Verlet solver resolves overlapping collisions over 4 substeps without velocity explosion.
*   PD controller applies torque matching target angles $\theta_d$; fatigue scales down gain $K_p$.
*   **QP-CBF Wall Avoidance (Negative Control 1):** The QP solver rejects force vectors that violate the CBF safety boundary $h(\mathbf{x}) \ge 0$, projecting forces onto the tangent space.
**Operator gate:** Auto-approve allowed.

#### P0.3 — `double_buffered_level_streamer` ☐
**Gap:** Performance & I/O · **working_dir:** Drizzlet · **meta_task_type:** `io_adapter`
**Intent:** Implement thread-safe double-buffered chunk loading, binary RLE serialization, and the MAPV (Multi-Agent Pathfinding Validation) / Conflict-Based Search (CBS) level solvability verification engine.
**Deliverables:**
*   `drizzlet/world/generation/generator.py` — bitwise coordinate offset mapping and double-buffered thread queues.
*   `drizzlet/world/serialization.py` — Numba-accelerated Run-Length Encoding (RLE) custom binary packer (`DRZLT02`).
*   `drizzlet/world/validation.py` — MAPV Conflict-Based Search solver checking species-specific locomotion capabilities.
**Tasks:**
*   T1: Coordinate mapping bit-shifts ($C_x = \text{Tile}_x \gg 5$, $\text{LocalTile}_x = \text{Tile}_x \& 31$).
*   T2: RLE compression and decompression algorithm.
*   T3: MAPV/CBS level path validation solver matching species profiles.
*   T4: Oracle (`tests/world/test_level_streamer.py`).
**Testable conditions (RED→GREEN):**
*   Coordinate shifting correctly maps negative coordinates to relative grid indexes.
*   RLE packer compresses a solid $32 \times 32$ chunk to under 50 bytes; decompression yields identical cell states.
*   **MAPV Validation:** Solver rejects maps containing disconnected caves that violate species capability thresholds, and accepts solvably connected configurations.
*   **Race-free Alternation (X12):** Double-buffer queues alternate correctly without deadlocks, races, or memory leaks over 1000 simulated ticks.
**Operator gate:** Auto-approve allowed.

#### P0.4 — `genome_morphology_engine` ☐
**Gap:** Creature Generation · **working_dir:** Drizzlet · **meta_task_type:** `state_machine`
**Intent:** Implement the Creature Morphology Engine and Genome Parser, parsing 128-bit genome keys into hierarchical skeleton DAGs and constructing procedural appendages.
**Deliverables:**
*   `drizzlet/physiology/genome.py` — 128-bit genome key bitmask extractor.
*   `drizzlet/physiology/morphology.py` — skeletal DAG hierarchy assembler and appendage factory.
**Tasks:**
*   T1: Genome parser extracting limb and organ indices.
*   T2: Skeletal DAG hierarchical construction algorithm.
*   T3: Procedural joint and appendage placement factory.
*   T4: Oracle (`tests/physiology/test_morphology.py`).
**Testable conditions (RED→GREEN):**
*   Genome parser decodes identical properties from a fixed 128-bit key.
*   DAG assembler creates joint structures matching segment counts without circular dependency loops.
**Operator gate:** Auto-approve allowed.

---

### WAVE 1 — Species Locomotion (Part A)

#### P1.1 — `myxophage_viscoplastic_fluid` ☐
**Gap:** Locomotion Asymmetry · **working_dir:** Drizzlet · **meta_task_type:** `state_machine`
**Intent:** Implement Myxophage non-Newtonian viscoplastic fluid rolling, momentum-conserving aquatic ejection, volume-conserving squeezing, and Cahn-Hilliard phase-field division.
**Deliverables:**
*   `drizzlet/locomotion/myxophage.py` — Herschel-Bulkley constitutive equations, ejection momentum tensors, and phase-field fission logic.
**Tasks:**
*   T1: Herschel-Bulkley flow solver.
*   T2: Cahn-Hilliard phase-field splitting logic.
*   T3: Aquatic ejection and volume conservation momentum transfer tensors.
*   T4: Oracle (`tests/locomotion/test_myxophage.py`).
**Testable conditions (RED→GREEN):**
*   **Viscoplastic Rolling (X1):** Velocity $\vec{v} = 0$ when shear stress $\|\boldsymbol{\tau}\| < \tau_y$; strain rate $\mathbf{D}$ scales super-linearly when $\|\boldsymbol{\tau}\| \ge \tau_y$ to tolerance $10^{-6}$.
*   Volume conservation check: squeezing deforms radial springs matching $S_{\text{longitudinal}} = V_{\text{total}}/S_{\text{lateral}}^2$.
*   Aquatic ejection transfers momentum matches:
    $$m_{\text{slug}} \Delta \vec{v}_{\text{slug}} = - m_{\text{fluid}} \vec{v}_{\text{ejected}}$$
*   **Negative Control (Negative Control 2):** Splitting is refused when membrane compression force is below the chemical potential barrier.
**Operator gate:** Auto-approve allowed.

#### P1.2 — `scolopendrid_kuramoto_ik` ☐
**Gap:** Locomotion Asymmetry · **working_dir:** Drizzlet · **meta_task_type:** `state_machine`
**Intent:** Implement Scolopendrid metachronal gait phase coupling, surface normal alignment, Jacobian pseudoinverse limb kinematics, and CCD (Cyclic Coordinate Descent) sensory/antennae kinematic solvers.
**Deliverables:**
*   `drizzlet/locomotion/scolopendrid.py` — Kuramoto coupled oscillator matrix, Jacobian $J^+$ solvers, and CCD limb tracking models.
**Tasks:**
*   T1: Kuramoto oscillator matrix.
*   T2: Joint angle Jacobian solver with null-space projection:
    $$\delta\mathbf{q} = \mathbf{J}^+ \delta\mathbf{x} + (\mathbf{I} - \mathbf{J}^+ \mathbf{J}) \delta\mathbf{q}_0$$
*   T3: CCD kinematic solver for antennae and tactile appendages.
*   T4: Oracle (`tests/locomotion/test_scolopendrid.py`).
**Testable conditions (RED→GREEN):**
*   **Metachronal Gait (X2):** Phase offset $\psi_{ij} = \pi \pm 0.05$ below velocity $v_t$ (tripod), and shifts to wave array $\psi_{ij} = \frac{2\pi}{24} \pm 0.05$ above $v_t$.
*   Leg IK plants claws on ceiling normal vectors; ceiling traversal is allowed when contact count $N_{\text{legs}} \ge 6$, and fails closed (initiates fall) at $N_{\text{legs}} < 6$.
*   CCD solver converges antennae tips to local vibration points within 15 iterations.
**Operator gate:** Auto-approve allowed.

#### P1.3 — `pterovelum_unsteady_stall` ☐
**Gap:** Locomotion Asymmetry · **working_dir:** Drizzlet · **meta_task_type:** `state_machine`
**Intent:** Implement Pterovelum unsteady aerodynamics, Goman-Khrabrov separation dynamic stall, momentum-conserving transition to glide, Gaussian thermal updraft forces, and Dive Slam shockwave mechanics.
**Deliverables:**
*   `drizzlet/locomotion/pterovelum.py` — Goman-Khrabrov separation model, glide transition momentum tensors, Dive Slam shockwaves, and lift/drag solvers.
**Tasks:**
*   T1: Goman-Khrabrov stall separation solver.
*   T2: Updraft velocity field resolver and glide momentum tensors.
*   T3: Dive Slam shockwave resolver.
*   T4: Oracle (`tests/locomotion/test_pterovelum.py`).
**Testable conditions (RED→GREEN):**
*   **Aerodynamic Stall (X3):** Lift coefficient $C_L(\alpha_{\text{down}}) \neq C_L(\alpha_{\text{up}})$ for $\alpha = 15^\circ$ during a pitch cycle, showing hysteresis loop area offset $> 0.15$.
*   Glide transition projects prior momentum $\vec{p}$ onto the wing-tangent plane, conserving linear energy.
*   Dive slam from altitude $> 10\text{m}$ generates a shockwave propagating radial impulse force to physics targets within $3.0\text{m}$.
*   **Negative Control (Negative Control 3):** Glider entering stall speed ($v < v_{\text{stall}}$) drops lift to zero, forcing an uncontrollable dive state.
**Operator gate:** Auto-approve allowed.

#### P1.4 — `adhesipod_jkr_peeling` ☐
**Gap:** Locomotion Asymmetry · **working_dir:** Drizzlet · **meta_task_type:** `state_machine`
**Intent:** Implement Adhesipod JKR contact adhesion, Kendall thin-film peeling, and chromatophore standstill camouflage.
**Deliverables:**
*   `drizzlet/locomotion/adhesipod.py` — JKR molecular contact force equations and Kendall peeling model.
**Tasks:**
*   T1: JKR contact solver.
*   T2: Kendall thin-film peeling equations.
*   T3: Oracle (`tests/locomotion/test_adhesipod.py`).
**Testable conditions (RED→GREEN):**
*   **Directional Adhesion (X4):** Adhesion force $F_{\text{grip}} > 0$ when tension angle $\theta \to 0$ (parallel to setae), and drops to $0$ as $\theta \to \frac{\pi}{2}$ (normal to surface).
*   Stillness detection: remaining stationary for 150 simulation ticks interpolates sprite colors to match background, reducing creature detection radius $R_{detect}$ by $85\%$.
**Operator gate:** Auto-approve allowed.

---

### WAVE 2 — Asymmetric Locomotion (Part B)

#### P2.1 — `saltator_muscle_landing` ☐
**Gap:** Locomotion Asymmetry · **working_dir:** Drizzlet · **meta_task_type:** `state_machine`
**Intent:** Implement Saltator Hill-Type muscle-tendon forces, Hunt-Crossley non-linear impact damping, and seismic shockwave ground fracturing.
**Deliverables:**
*   `drizzlet/locomotion/saltator.py` — Hill-Type CE/SE/PE muscle models and Hunt-Crossley contact solvers.
**Tasks:**
*   T1: Hill-Type muscle-tendon force loop.
*   T2: Hunt-Crossley impact damping model.
*   T3: Oracle (`tests/locomotion/test_saltator.py`).
**Testable conditions (RED→GREEN):**
*   **Muscle Landing (X5):** Normal force $F_{\text{contact}} = k x^n + \lambda x^n \dot{x}$ has no discontinuity at boundary crossover ($x=0$); recovery duration scales linearly with impact velocity.
*   Ground impact above $10 \text{ m/s}$ propagates a radial shockwave, applying forces to adjacent physics bodies and fracturing fragile tiles.
**Operator gate:** Auto-approve allowed.

#### P2.2 — `bathynaut_cavitation_propulsion` ☐
**Gap:** Locomotion Asymmetry · **working_dir:** Drizzlet · **meta_task_type:** `state_machine`
**Intent:** Implement Bathynaut variable-mass jet propulsion, undulatory swimming drag forces, and Rayleigh-Plesset cavitation shockwaves.
**Deliverables:**
*   `drizzlet/locomotion/bathynaut.py` — Variable-mass thrust, undulatory aquatic hydrodynamics ($F_{\text{hydro}, i}$), and Rayleigh-Plesset bubble solvers.
**Tasks:**
*   T1: Variable-mass momentum thrust equation.
*   T2: Rayleigh-Plesset cavitation bubble collapse simulator.
*   T3: Undulatory swimming force and drag equations.
*   T4: Oracle (`tests/locomotion/test_bathynaut.py`).
**Testable conditions (RED→GREEN):**
*   Thrust acceleration scales with water mass flow rate: $m(t) \frac{d\vec{v}}{dt} = \vec{F}_{\text{ext}} + \frac{dm_w}{dt} \vec{v}_{\text{rel}}$.
*   Expelling all water reserves triggers a cavitation shockwave, applying a 75-simulation-tick stun to target entities within a 2.5m rear radius.
*   Undulatory swimming generates forward drag-balance thrust matching $F_{\text{hydro}} \propto f^2 A^2 \cos(\theta)$.
*   **Negative Control:** Out-of-water crawling applies high friction coefficient ($\mu_k = 1.2$) and disables jet thrust.
**Operator gate:** Auto-approve allowed.

#### P2.3 — `geoborer_mohrcoulomb_drill` ☐
**Gap:** Locomotion Asymmetry · **working_dir:** Drizzlet · **meta_task_type:** `state_machine`
**Intent:** Implement Geo-Borer Mohr-Coulomb limit cavity pressure boring resistance, Subterranean Sonar navigation mapping, and continuous peristaltic contraction waves.
**Deliverables:**
*   `drizzlet/locomotion/geoborer.py` — Mohr-Coulomb boring resistance equations, Subterranean Sonar solvers, and peristaltic gait control loops.
**Tasks:**
*   T1: Mohr-Coulomb limit pressure calculator.
*   T2: Peristaltic continuous wave gait.
*   T3: Subterranean Sonar locator and path mapping solver.
*   T4: Oracle (`tests/locomotion/test_geoborer.py`).
**Testable conditions (RED→GREEN):**
*   Drilling speed scales inversely with soil density: $v_{\text{bore}} = v_{\text{max}} \left(1 - \frac{\rho_{\text{soil}}}{\rho_{\text{limit}}}\right)$.
*   Subterranean sonar scans reveal block density layouts in a $5.0\text{m}$ radius through solid terrain.
*   **Negative Control:** Striking bedrock ($\rho_{\text{soil}} \ge \rho_{\text{limit}}$) halts drilling and applies an opposite recoil impulse to the character.
**Operator gate:** Auto-approve allowed.

#### P2.4 — `glossaraptor_viscoelastic_swing` ☐
**Gap:** Locomotion Asymmetry · **working_dir:** Drizzlet · **meta_task_type:** `state_machine`
**Intent:** Implement Glossa-Raptor viscoelastic fractional swing dynamics, Hooke's spring-damper tongue cables, Whip-Trigger snapping, Lasso-pulling, and Lagrangian swing constraint and momentum release solvers.
**Deliverables:**
*   `drizzlet/locomotion/glossaraptor.py` — Fractional Maxwell-Kelvin-Voigt swing solvers, Whip-Trigger snapping, Lasso-pull, Lagrangian constraint, and momentum release models.
**Tasks:**
*   T1: Fractional-order Maxwell-Kelvin-Voigt rope model.
*   T2: Lagrangian constrained swing solver.
*   T3: Swing release momentum projection solver.
*   T4: Whip-Trigger snapping and Lasso-pull target attraction dynamics.
*   T5: Oracle (`tests/locomotion/test_glossaraptor.py`).
**Testable conditions (RED→GREEN):**
*   Tongue tension follows fractional-order viscoelastic derivatives, exhibiting phase lag between stress and strain.
*   Releasing swing constraint at maximum angular velocity transfers momentum correctly into forward linear velocity: $\vec{v}_{\text{post}} = \mathbf{T}_{A \to B} \vec{v}_{\text{pre}}$.
*   Whip-Trigger impacts apply tensile attraction forces to target entities, pulling them toward the player's center of mass.
**Operator gate:** Auto-approve allowed.

---

### WAVE 3 — Environmental & World Simulation

#### P3.1 — `cauchy_stress_caves` ☐
**Gap:** Procedural World · **working_dir:** Drizzlet · **meta_task_type:** `state_machine` (complex geometry engine)
**Intent:** Implement world generation, Cauchy stress tensor fault propagation, WFC structural placement, Euler buckling load limits, and vectorized Voronoi biome coordinate lookups.
**Deliverables:**
*   `drizzlet/world/generation/generator.py` — unified world generator pipeline.
*   `drizzlet/world/generation/tectonic.py` — Cauchy stress tensor field model and vectorized Voronoi lookup table (LUT).
*   `drizzlet/world/generation/wfc.py` — Tectonically Constrained WFC room sockets and Euler-Bernoulli buckling load checkers.
**Tasks:**
*   T1: Cauchy stress tensor fault plane propagation:
    $$\tau_{\text{shear}} \ge C_0 + \mu_0 \sigma_n$$
*   T2: Vectorized 3D Voronoi biome lookup checking Temperature, Moisture, and Depth space.
*   T3: WFC structural load tree checker.
*   T4: Hydraulic particle erosion simulator.
*   T5: Oracle (`tests/world/test_tectonic_generator.py`).
**Testable conditions (RED→GREEN):**
*   **Organic Caverns (X7):** Cave path tortuosity factor $\tau > 1.4$ and width variance standard deviation $\sigma > 2.0$ tiles.
*   **WFC Buckling (X6):** Columns stand under load $P < \frac{\pi^2 E I}{L^2}$; columns collapse if $P \ge P_{cr}$ (negative control).
*   Voronoi lookup matches correct biome indices over 1000 randomized 3D coordinate inputs.
*   Hydraulic erosion deposits sediment in low-velocity basins, forming realistic pools and crags.
**Operator gate:** Auto-approve allowed.

#### P3.2 — `mrmca_cellular_dynamics` ☐
**Gap:** Material Simulation · **working_dir:** Drizzlet · **meta_task_type:** `state_machine`
**Intent:** Implement Multiphase Reactive Material Cellular Automata (MRMCA) tracking density balancing, Fourier thermal conduction, reaction-rate heat generation, canopy photosynthesis, advection-diffusion spore pods, surface tension liquid skimming, tool degradation, acid pools, and Crystal Spirelands Snell's law optical refraction.
**Deliverables:**
*   `drizzlet/world/simulation/mrmca.py` — unified reactive material cellular automata solver.
*   `drizzlet/world/simulation/canopy.py` — plant canopy growth and transpiration calculator.
*   `drizzlet/world/simulation/crystal.py` — Crystal Spirelands conduction grid and Snell's law refraction indexer.
**Tasks:**
*   T1: Multiphase cellular automata slide vectors and liquid balancing.
*   T2: Fourier thermal conduction with reaction-rate heat generation.
*   T3: Canopy oxygen photosynthesis and transpiration.
*   T4: Spore pod advection-diffusion-clearing algorithm.
*   T5: Acid pool pH kinetics, surface tension skimming, and tool degradation.
*   T6: Crystal Spirelands piezoelectric conduction grid and Snell's law refraction.
*   T7: Oracle (`tests/world/test_mrmca_simulation.py`).
**Testable conditions (RED→GREEN):**
*   Liquid balancing flows laterally based on local density gradients $\Delta\rho$.
*   Fourier heat conduction propagates through solid blocks; chemical reaction rate heat generation follows.
*   Canopy oxygen production matches target saturation curves relative to local light intensity $I_{local}$.
*   Acid pool contact degrades player tools at rates proportional to pH values; liquid surfaces support particle skimming when normal force is below surface tension bounds.
*   Light paths refracting through Crystal Spirelands follow Snell's law ($n_1 \sin\theta_1 = n_2 \sin\theta_2$) within tolerance $10^{-4}$.
**Operator gate:** Auto-approve allowed.

#### P3.3 — `baroclinic_pressure_cycle` ☐
**Gap:** Weather Simulation · **working_dir:** Drizzlet · **meta_task_type:** `state_machine`
**Intent:** Implement convective baroclinic pressure cycle storm systems, gas grid advection-diffusion, shelter sealing isolation protocols, and starved-state serialization.
**Deliverables:**
*   `drizzlet/weather/pressure_cycle.py` — baroclinic storm and pressure gradient calculators.
*   `drizzlet/world/simulation/gas_grid.py` — advection-diffusion-combustion solvers.
*   `drizzlet/world/shelter.py` — shelter sealing, attunement, and starved-state binary serialization.
**Tasks:**
*   T1: Convective baroclinic pressure equations.
*   T2: Scent and gas grid advection-diffusion equations.
*   T3: Shelter physical sealing and starved-state serialization protocol.
*   T4: Oracle (`tests/weather/test_storm_cycle.py`).
**Testable conditions (RED→GREEN):**
*   Atmospheric pressure scales with elevation. Condensation triggers rain particles when temperature drops below the dew point $T_d$.
*   Gas concentration diffuses via advection-diffusion.
*   Shelter sealing closes gates when attunement scan completes; starved-state serialization writes active world variables to a clean binary dump.
**Operator gate:** Auto-approve allowed.

---

### WAVE 4 — Physiology, Combat & Diegetic UI

#### P4.1 — `hormone_reaction_diffusion_skin` ☐
**Gap:** Rendering & Shaders · **working_dir:** Drizzlet · **meta_task_type:** `refactor` (to verify shader math stability)
**Intent:** Implement Gray-Scott reaction-diffusion skin shaders, coupling feed/kill parameters directly to Adrenaline and Cortisol concentrations.
**Deliverables:**
*   `drizzlet/shaders/reaction_diffusion.py` — reaction-diffusion texture generator.
**Tasks:**
*   T1: Gray-Scott model solver.
*   T2: Hormone coupling: $F(\text{Adrenaline})$, $k(\text{Cortisol})$.
*   T3: Oracle (`tests/shaders/test_skin_shader.py`).
**Testable conditions (RED→GREEN):**
*   **Skin Shader (X9):** F & k parameter shifts morph skin spots into stripes during high Adrenaline/Cortisol states. Autocorrelation anisotropy ratio exceeds $2.0$ for stripes, and stays $\approx 1.0$ for spots.
*   **Steady-state Stability:** MSE between concentration grids $v(\mathbf{x}, T)$ and $v(\mathbf{x}, T+100)$ stays $< 10^{-8}$ once steady-state is reached.
*   **Negative Control:** Calm hormone states maintain a stable spot configuration without pattern drift.
**Operator gate:** Auto-approve allowed.

#### P4.2 — `homeostatic_glucose_temp_hydration` ☐
**Gap:** Creature AI & Biology · **working_dir:** Drizzlet · **meta_task_type:** `state_machine`
**Intent:** Implement Homeostatic Regulation Models (including osmotic cellular hydration and anaerobic lactic acid accumulation), Arrhenius temperature factors, CES utility selection, Boids topological flocking, Spatially Explicit Population Dynamics (Reaction-Diffusion Lotka-Volterra), and wave-propagation sensory attenuation.
**Deliverables:**
*   `drizzlet/physiology/homeostasis.py` — homeostatic energy, temperature, osmotic hydration ($\theta_{cell}$), lactic acid ($L_a$), and hydration models.
*   `drizzlet/ai/decision_engine.py` — CES utility response curves.
*   `drizzlet/ai/flocking.py` — topological SPP flocking, Voronoi pack hunting, and spatial Lotka-Volterra predator-prey dynamics.
*   `drizzlet/ai/sensors.py` — visual, acoustic, and vibrational wave solvers.
**Tasks:**
*   T1: Homeostatic regulation loops, osmotic hydration, lactic acid, and Arrhenius scaling:
    $$\text{Rate}(T) = \text{Rate}_0 \cdot Q_{10}^{\frac{T - T_0}{10}}$$
*   T2: CES utility selection and sigmoidal Hill curves.
*   T3: Topological flocking ($N_c = 7$), Voronoi space partitioning, and spatial Lotka-Volterra dynamics.
*   T4: Wave-propagation sensory fields (visual diffraction, ISO 9613-1 acoustics, Rayleigh surface waves, Keller-Segel wind-advected scent grids).
*   T5: Oracle (`tests/physiology/test_homeostasis_ai.py`).
**Testable conditions (RED→GREEN):**
*   **Homeostasis (X10):** Stamina recovery rate scales exactly by $Q_{10}$ temperature coefficient.
*   Voronoi partitioning allocates pack hunting roles (Drivers, Flankers, Ambushers) based on prey distance.
*   **Acoustic attenuation (X8):** Attenuation coefficient matches ISO 9613-1 standards under changing humidity.
*   Vibrational sensors triangulate target locations via bilateral phase delay over Rayleigh surface waves.
**Operator gate:** Auto-approve allowed.

#### P4.3 — `viscoelastic_kelvin_voigt_combat` ☐
**Gap:** Combat Physics · **working_dir:** Drizzlet · **meta_task_type:** `state_machine`
**Intent:** Implement Kelvin-Voigt viscoelastic soft tissue damage, Torricelli blood hemorrhages, skeletal stress fractures with pain feedback loop, piezoelectric harpoons, player tactical tools (Verlet Grappling, Colloidal Spores, Waveguide total internal reflection, Acoustic Locators with predator disorientation), and flora hazards (Maw-Ferns, Puff-Caps, Spring-Moss).
**Deliverables:**
*   `drizzlet/combat/damage.py` — Kelvin-Voigt tissue model and skeletal stress limits.
*   `drizzlet/combat/hemorrhage.py` — Torricelli-based blood loss models.
*   `drizzlet/combat/weapons.py` — Resonant Piezoelectric Harpoon (PZT) crystal equations.
*   `drizzlet/combat/tools.py` — Verlet grappling line, colloidal aerosol spore solver, waveguide total internal reflection, and acoustic locator sonar solver.
*   `drizzlet/combat/hazards.py` — Maw-ferns, Puff-caps, Spring-moss restitution $e(v_{in})$, and Brambles.
**Tasks:**
*   T1: Kelvin-Voigt viscoelastic damage solver:
    $$\sigma(t) = E \epsilon(t) + \eta \frac{d\epsilon}{dt}$$
*   T2: Torricelli hemorrhage loop.
*   T3: Piezoelectric Harpoon voltage generation.
*   T4: Player tactical tools (Verlet grappling, Spore cloud advection, Waveguide internal reflection, Sonar triangulation).
*   T5: Fungal hazards physics, Maw-Fern snapping, Puff-cap stress, and Spring-Moss non-linear restitution $e(v_{in})$.
*   T6: Pain feedback spasms, waveguide refractive tuning, and acoustic locator disorientation mode.
*   T7: Oracle (`tests/combat/test_viscoelastic_combat.py`).
**Testable conditions (RED→GREEN):**
*   **Viscoelastic Damage (X11):** Tissue strain matches cavitation deformation; hemorrhage rate scales with arterial pressure.
*   Harpoon impact produces voltage proportional to impact force; voltage creates arcing if target permittivity matches wetness boundaries.
*   Verlet grappling line snaps when force exceeds material yield limit.
*   Spring-Moss returns vertical launch velocity based on non-linear restitution curve.
*   Pain feedback spasms apply sudden random impulse deviations to player velocity vectors, while stamina consumption rates double during high pain stress states.
*   **Negative Control (Negative Control 4):** Harpoon arcing is refused when hitting dry targets.
**Operator gate:** Auto-approve allowed.

#### P4.4 — `diegetic_dielectric_hud` ☐
**Gap:** Diegetic UI · **working_dir:** Drizzlet · **meta_task_type:** `refactor`
**Intent:** Implement the diegetic dielectric interface representing player status through relative skin permittivity and electrical conductivity.
**Deliverables:**
*   `drizzlet/combat/hud.py` — relative permittivity and moisture conductivity calculations.
*   `drizzlet/shaders/hud_effects.py` — Pygame rendering for Fresnel moisture, coronal sparks, and bioluminescent warning pulses.
**Tasks:**
*   T1: Dielectric skin model ($\epsilon_r$ and conductivity $\sigma_s$).
*   T2: Pygame HUD shader effects.
*   T3: Oracle (`tests/combat/test_dielectric_hud.py`).
**Testable conditions (RED→GREEN):**
*   Relative permittivity $\epsilon_r$ and conductivity $\sigma_s$ scale dynamically with player moisture levels.
*   Low stamina triggers coronal spark effects; low hydration reduces fresnel skin moisture reflectivity.
**Operator gate:** Auto-approve allowed.

---

### P-CAPSTONE — `e2e_gameplay_acceptance` ☐
**Gap:** Capstone Integration · **working_dir:** Drizzlet · **meta_task_type:** `test_acceptance`
**Intent:** Perform end-to-end integration testing, running all 8 locomotion controllers, biome generation, homeostatic AI, and viscoelastic combat at 60Hz.
**Deliverables:**
*   `tests/test_drizzlet_capstone.py` — comprehensive end-to-end simulation test suite.
**Tasks:**
*   T1: Integrated gameplay loop running at 60Hz.
*   T2: Multi-system validation (locomotion + biomes + AI + combat).
*   T3: Oracle (`tests/test_drizzlet_capstone.py`).
**Testable conditions (RED→GREEN):**
*   Verifies that all 8 playable species successfully traverse a procedurally generated level validated by MAPF-CBS.
*   Asserts that all system states (Verlet particle solver, MRMCA cellular automata, homeostatic regulation loops, and viscoelastic tissue damage) tick concurrently without stability degradation or memory leaks.
**Operator gate:** Auto-approve allowed.

---

## 5. Cross-cutting acceptance gates (inherited by every contract)

Every leaf task built through JanusMaskEX must clear the standard pipeline gates:

1.  **AST Validity**: Checked using `ast.parse` to block code syntax errors.
2.  **No-Net Sandbox Enforcement**: Verification runs inside a bubblewrap sandbox with `network: false` to guarantee isolated execution.
3.  **Lockfile-Only Venv Integrity**: Verification runs strictly within a virtual environment built using the target's pinned lockfiles, blocking version drift.
4.  **Property-Based Diff-Fuzzing**: Applied to fuzzer-compliant tasks to assert mathematical equivalence over 1000 random inputs.
5.  **Pre-committed Oracles**: Every task must pass its pre-committed `verification_command` (RED-before / GREEN-after, non-vacuous).
6.  **Negative Control Invariants**: Safety limits and physical barriers must be explicitly tested via negative control inputs (ensuring safety violations fail closed).
7.  **Wire-up Module Check**: New symbols and modules must reach a live root at accept.

---

### 5A. Target Workspace & Sandbox Registration Configuration

To execute tasks and run verifications successfully under JanusMaskEX, the target workspace must be configured as follows:

1.  **Allowlist Directory Registration**:
    The absolute path to the target repository (`/home/xnihil0zer0/AI-Data/Drizzlet`) must be explicitly appended to the JanusMask allowlist at `/home/xnihil0zer0/AI-Data/JanusMaskEX/state/control/autowork/external_roots.allow`. Absent this registration, bootstrap will fail with `BootstrapRefused`.
2.  **Clean Repository Constraint**:
    The target repository must maintain a clean Git worktree. Any uncommitted files will trigger the `EXTERNAL_DIRTY_GATE` and abort the synthesis dispatch loop.
3.  **Interpreter Alignment & Virtual Environment**:
    The target repository must contain an active virtual environment at `/home/xnihil0zer0/AI-Data/Drizzlet/.venv/bin/python`. This environment must have ABI compatibility with the parent system's Python interpreter and contain all pinned dependencies (`pygame`, `numpy`, `numba`, `hypothesis`) pre-installed.

---

## 6. Risk / roadblock register

| Risk | Impact | Mitigation / watch |
|---|---|---|
| **Numba JIT Sandbox Constraints** | High — JIT compiler failures inside the strict bwrap jail. | Pre-warm Numba caches or mount the compiler cache directory read-only. |
| **MAPV Pathfinding Latency** | Medium — Complex pathfinding agents slow down level validation. | Run MAPF-CBS validation using spatial heuristics on a low-resolution navmesh. |
| **Viscoelastic Numerical Explosions** | High — Visual meshes explode under high-velocity impacts. | Enforce rigid-body substepping and Hunt-Crossley impact normal limits. |
| **Dielectric Sweep Overhead** | Medium — Dynamic permittivity checks slow down the Pygame loop. | Vectorize relative permittivity equations using NumPy array slices. |
| **Dual-Agent Math Divergence** | High — Claude & Gemini write mathematically correct but syntactically incompatible solvers. | Keep mathematical specifications narrow; use pre-committed oracles to force signature alignment. |

---

## 7. Rollup & status ledger

| Contract | Gap | Shape | Tasks (est.) | Status | Landed (sha / date) |
|---|---|---|---:|:---:|---|
| P0.1 math_frameworks | Math Core | brief | 4 | ☐ | |
| P0.2 base_rigidbody_physics | Physics Core | brief | 4 | ☐ | |
| P0.3 double_buffered_level_streamer | World I/O | brief | 4 | ☐ | |
| P0.4 genome_morphology_engine | Creature Gen | brief | 4 | ☐ | |
| P1.1 myxophage_viscoplastic_fluid | Locomotion | brief | 4 | ☐ | |
| P1.2 scolopendrid_kuramoto_ik | Locomotion | brief | 4 | ☐ | |
| P1.3 pterovelum_unsteady_stall | Locomotion | brief | 4 | ☐ | |
| P1.4 adhesipod_jkr_peeling | Locomotion | brief | 3 | ☐ | |
| P2.1 saltator_muscle_landing | Locomotion | brief | 3 | ☐ | |
| P2.2 bathynaut_cavitation_propulsion | Locomotion | brief | 4 | ☐ | |
| P2.3 geoborer_mohrcoulomb_drill | Locomotion | brief | 4 | ☐ | |
| P2.4 glossaraptor_viscoelastic_swing | Locomotion | brief | 5 | ☐ | |
| P3.1 cauchy_stress_caves | Biomes | brief | 5 | ☐ | |
| P3.2 mrmca_cellular_dynamics | Biomes | brief | 7 | ☐ | |
| P3.3 baroclinic_pressure_cycle | Weather | brief | 4 | ☐ | |
| P4.1 hormone_reaction_diffusion_skin | Shaders | brief | 3 | ☐ | |
| P4.2 homeostatic_glucose_temp_hydration | AI/Physiology | brief | 5 | ☐ | |
| P4.3 viscoelastic_kelvin_voigt_combat | Combat | brief | 7 | ☐ | |
| P4.4 diegetic_dielectric_hud | HUD | brief | 3 | ☐ | |
| P-CAPSTONE e2e_gameplay_acceptance | Integration | brief | 3 | ☐ | |
| **Grand Total** | | | **84** | | |

---

## 8. Deviations from the original plan & how the forward plan accounts for them

1.  **Scolopendrid and Myxophage Locomotion**: While full physical ragdoll gaits are complex, their core mathematical models (Kuramoto oscillator matrices and Herschel-Bulkley flow solvers) are implemented as numerical backends in Wave 1 and tested directly.
2.  **Euler-Bernoulli buckling in WFC**: Rather than running active, continuous beam-buckling stress solvers during gameplay, structural column load capacities are pre-computed during level generation, converting real-time loads into simple static limits.
3.  **Headless Pygame display**: Pygame initialization requires a display device. To prevent verification crashes in the headless bwrap jail, display rendering is bypassed in tests; oracles assert raw byte copy speeds and rendering buffer updates rather than screen blits.
4.  **HLSL Shaders vs Numba**: While the design documents describe the Gray-Scott shader in HLSL, Drizzlet runs on a CPU-based Pygame engine. To ensure compatibility, Gray-Scott texture calculations are implemented in Numba-compiled Python, generating texture arrays that are mapped directly to Pygame surfaces.
