# Drizzlet Visual Testing Loop — Deliverables & Acceptance Contract

**Created:** 2026-06-28 · **Status:** WORKING AGREEMENT
**Companion to:** `visual_testing_implementation_plan.md`

---

## 1. Purpose and Scope

This document specifies the **acceptance contract** for the Drizzlet Headless Visual Testing Loop. It details the concrete deliverables (modules, APIs, classes, and configurations), the testable conditions required to prove the system works (RED→GREEN oracle expectations), and the status of each deliverable.

**Status Legend:** ☐ not started · ◐ in flight · ☑ landed+verified · ⛔ blocked.

---

## 2. Program-Level Exit Criteria

These are the end-to-end testable conditions that verify the entire integration succeeded:

| # | Exit Condition | Verification Method | Status |
|---|---|---|---|
| **E1** | **Headless GUI Sandbox Containment** | Pygame runs in Xvfb inside Bubblewrap; verify `/` is read-only and `/tmp/.X11-unix` is accessible but write-protected. | ☐ |
| **E2** | **Thread-Safe Diagnostic REST API** | REST API responds to `GET /api/state` immediately using pre-serialized snapshots, and `POST /api/input` injects events processed synchronously by Pygame. | ☐ |
| **E3** | **Simulated Input Integrity** | Drag-and-drop actions inject MOUSEMOTION sequences that update game/physics states (e.g. fatigue stamina drop) without event queue flooding. | ☐ |
| **E4** | **Resilient Screencasting & Tiling** | SIGKILL termination of FFmpeg leaves a readable fMP4 file, and short videos result in a black fallback contact sheet. | ☐ |
| **E5** | **Dynamic Prompt Generation** | Prompt generator parses keyword specs from `DESIGN_DOCUMENT.md` using heading-body blocks, score heuristics, and sanitizes output backticks. | ☐ |
| **E6** | **FSM Backtracking & Remediation** | Rejections write retry counts atomically to disk (atomic rename under flock) and trigger the parameter engine to update settings (e.g. `physics_dt`) for a retry. | ☐ |

---

## 3. Per-Contract Deliverables & Testable Conditions

### WAVE 0 — Sandbox mounts and headless execution

#### P0.1 — Sandbox Mounts & Graphics Acceleration Bypass  ☐
* **Intent:** Run Pygame headlessly inside Bubblewrap with isolated X11 sockets, software rendering bypass, and audio socket redirection.
* **Deliverables:**
  * `harness/agent_jail.py` — modify `build_jail_argv` to append `--ro-bind /tmp/.X11-unix /tmp/.X11-unix` and bind PulseAudio/Pipewire sockets under `XDG_RUNTIME_DIR`.
  * `harness/orchestrator.py` — add `env["LIBGL_ALWAYS_SOFTWARE"] = "1"` to force Mesa client-side rasterization.
* **Testable conditions:**
  * Jailed Pygame successfully starts using the `x11` SDL video driver.
  * Jailed `pygame.mixer` successfully connects to audio services over mapped sockets without exposing `/dev/snd`.
  * Attempts by the jailed process to delete or edit sockets in `/tmp/.X11-unix` raise `EROFS` (Read-only file system).
  * Mesa does not attempt to query host hardware-accelerated GPU device nodes.

---

### WAVE 1 — Diagnostic REST API & Main Loop Integration

#### P1.1 — Drizzlet Diagnostic API (`drizzlet_api.py`)  ☐
* **Intent:** Deploy http-server on background thread using standard libraries to expose state and ingest inputs, avoiding lock contention and event dict value errors.
* **Deliverables:**
  * `drizzlet/drizzlet_api.py` — zero-dependency API server exposing `/api/state`, `/api/input`, and `/api/lifecycle` utilizing pre-serialized snapshots and direct event mapping.
* **Testable conditions:**
  * `GET /api/state` retrieves accurate JSON metrics (score, stamina, coordinates) thread-safely with sub-microsecond lock holds.
  * `POST /api/input` posts standard pygame events (e.g. `pygame.MOUSEBUTTONDOWN`) directly into the queue.
  * Drag-and-drop events cap motion steps to a maximum of 20 to avoid queue flooding.
  * Event dictionary constructor contains no redundant `"type"` key.

#### P1.2 — Main Loop Event Hooks (`main.py`)  ☐
* **Intent:** Wire input injection events and pre-serialized snapshot updates into Drizzlet's main loop.
* **Deliverables:**
  * `drizzlet/main.py` — update event fetching loop (`pygame.event.get()`) to process standard Pygame inputs. Update frame boundary to write pre-serialized state snapshots.
* **Testable conditions:**
  * Injected click events trigger UI button click actions.
  * Injected drag-and-drop coordinates successfully move Verlet body joints, causing stamina depletion.
  * Querying state retrieves the most recent frame's coordinates immediately without dictionary size modification crashes.

---

### WAVE 2 — Capture and Transcoding

#### P2.1 — fragmented MP4 Screencasting  ☐
* **Intent:** Record screen frames from virtual displays using crash-resilient settings.
* **Deliverables:**
  * `harness/media_manager.py` — modify `start_screencast` to use `-movflags empty_moov+default_base_moof` and `-flush_packets 1`.
* **Testable conditions:**
  * Triggering `SIGKILL` on the FFmpeg capture process leaves a playable, decodable output `.mp4` file.
  * Dynamic resolution detection queries window dimensions using `xdpyinfo`, falling back to `1280x1024` on error.

#### P2.2 — Contact Sheet Stitching  ☐
* **Intent:** Transcode video recordings into compressed 3x3 tiled sheets with border overlays and frame indices.
* **Deliverables:**
  * `harness/media_manager.py` — modify `generate_contact_sheet` to parse frames, add overlays, and layout tiling.
* **Testable conditions:**
  * Recording durations $< 9$ seconds trigger color fallback to output a static black frame instead of crashing.
  * Tiled filter commands use unescaped commas for syntax compliance.
  * Output contact sheet overlays frame indexes (0-8) to aid vision model context checks.

---

### WAVE 3 — Prompt System and Backtracking

#### P3.1 — Dynamic Prompt Engineering  ☐
* **Intent:** Generate goal-driven prompts mapping layout frames to design specs using section-splitting and relevance scores.
* **Deliverables:**
  * `harness/visual_prompt_generator.py` — implement `OptimizedVisualPromptGenerator` class and `parse_json_response`.
* **Testable conditions:**
  * Inputting goal `"Verify metachronal gait"` extracts the `scolopendrid` locomotion segment from `DESIGN_DOCUMENT.md` automatically, avoiding context bloat and greedy backtracking.
  * Support for all 8 Drizzlet species, biomes, combat, and ecosystem AI components is present.
  * JSON parser wrapper correctly strips markdown fences (backticks) from Gemini's output before loading.

#### P3.2 — FSM Backtracking & Parameter Remediation  ☐
* **Intent:** Parse visual critiques, persist retry logs, and adjust simulation parameters.
* **Deliverables:**
  * `harness/remediation_engine.py` — implement `RemediationEngine` class.
  * `harness/state.py` — implement atomic, locked state write helpers (`update_task_backtrack_count`).
* **Testable conditions:**
  * On reject verdict, the engine extracts visual bug descriptions and decreases `physics_dt` or increases active ragdoll PD gains based on the critique.
  * Backtracking states (retry counts) are persisted atomically using same-directory temp writes under exclusive flock, avoiding state loss under concurrency.
  * Control-flow exceptions propagate correctly without being swallowed by catch-all FSM error handlers.
