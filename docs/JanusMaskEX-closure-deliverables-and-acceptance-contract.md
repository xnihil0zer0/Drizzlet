# JanusMaskEX Deliverables & Acceptance Contract — Part 1

**Created:** 2026-06-26 · **Status:** LIVING DOCUMENT — estimate, not a hard spec.
**Companion to:** `AUTONOMY_GAPS.md` (the master gap analysis) and `PROVENANCE_REVIEW_04_roi_priority.md` (ROI review).
**Build vehicle:** JanusMaskEX self-build (`/home/xnihil0zer0/AI-Data/JanusMaskEX`, the `harness/` package + config/scripts).

---

## 0. Purpose, status, and how to use/update this document

This is the **acceptance contract** for the JanusMaskEX autonomy gaps and pipeline optimizations. It enumerates, for every item, the concrete **deliverables** (files/symbols), the **testable conditions** that prove the deliverable WORKS (phrased as pre-committed RED→GREEN oracle assertions), the **wire-up / reachability** requirement, the **operator gates** (decision files, allowlists), and a **status checkbox**.

It is deliberately parallel to the JanusMask contract system:

| JanusMask concept | This document's analogue |
|---|---|
| **Brief** (`brief_hooks_<slug>.md`) | a numbered contract block (`P0.1`, `P1.1`, …) |
| **Epic** (`epic: true`) | a contract marked **EPIC** that decomposes into child contracts |
| **Plan task / leaf** | a `T#` row under a contract, one file/one symbol |
| **Oracle** (`verification_command`, RED-before/GREEN-after) | the **Testable conditions** under each task/contract |
| **Acceptance gates** (AST · diff-fuzz · oracle · wire-up · RO-parent) | §5 (inherited by every contract) |
| **Decision file** (`state/control/decisions/<id>.json`) | the **Operator gate** field |

**This is NOT a hard requirement set.** Counts, file:line targets, and task splits are *estimates*; unknown roadblocks during implementation are expected. When reality diverges, **edit this file**: update the status checkbox, correct the deliverable/oracle, and append a dated note. Treat it as the single place to answer "what's left, and how will we know it's done."

**Legend (status):** ☐ not started · ◐ in flight (brief authored / partial) · ☑ landed+verified · ⛔ blocked (see note) · ⊘ descoped.

---

## 1. Contract discipline (the same product as JanusMask)

Every deliverable below obeys the JanusMask principle: **LLMs propose; pure deterministic verifiers decide; the author never grades its own exam.** Applied to the self-healing and autonomy enhancements, this means each contract's "done" is a **pre-committed oracle that is RED before the change and GREEN after**, and — for the trust-critical items — a **negative control** (a *failure* or *quarantine* condition that must be REFUSED or handled correctly) alongside the positive (successful execution under correct bounds). A deliverable that only proves "code runs" without a failure-refused companion is **vacuous** and does not satisfy this contract (the BUILT≠WORKS rule).

Two anti-self-exam invariants are load-bearing across the whole program:
1. **No self-contained mock or bypass may ever reach `verdict=confirmed` or skip required gates.** The retro-test of historical runs must verify the system behaves correctly on actual targets.
2. **The verdict is computed by separate pure gates over hashed evidence**, never returned by the agent that wrote the code, and carries an **unforgeable per-run nonce** + a **differential** (effect present post-detonation ∧ absent in the benign baseline).

---

## 1A. Parallelization posture (default: claude/gemini pairs, `parallel_cap: 5`)

The factory builds these contracts concurrently. **The live operating point for this program is `autowork.parallel_cap: 5`** (live `harness/config.yaml`), with `synthesis.active_agents: [claude, gemini]` — the dual-agent blind-draft differential discipline IS config-valid. This section is the front-end plan for *how* the contracts in §4 fan out.

**Prerequisites (without these, a wide cap is useless or unsafe):**
- **The agy pool is enabled** — `workers.agy_pool: {enabled: true, size: 8}` (size ≥ cap). With it off, concurrent Gemini halves race the shared `~/.gemini` HOME and corrupt each other's session/creds; the pool gives each Gemini half an isolated config dir.
- **Every brief declares `files_touched`.** The per-file veto (`can_run_parallel`) serializes any two tasks whose `files_touched` overlap, and `conservative_missing_files: true` makes an *undeclared*-files task conflict with everything → it never parallelizes.
- **Keep the dispatch frontier ≥4 wide.** Dispatch is starved unless ≥4 independent tasks are queued; the planner plans only ≤1 *unplanned* brief per iteration, so author the brief frontier ahead of the build frontier.

**Sources of parallelism (use these to fill the slots):**
- **Cross-repo** / **cross-module** tasks (different modules/files → no file overlap) can execute in parallel.
- **Independent items** such as Wave 0 (P0.1, P0.2) can run alongside Wave 1 tasks if their file footprints are disjoint.

**What stays serial (the floor — design around it, don't fight it):**
- **Same-file collisions**: Tasks editing the same core daemon files (`autowork_daemon.py`, `orchestrator.py`) must be serialized or staged carefully to avoid git merge conflicts.
- **Staging and Git lock serialization**: Git operations (staging, committing, and ff-merging) are protected by `git_commit.lock` which naturally serializes the final integration step.

---

## 2. Program-level exit criteria (the "it now WORKS" definition)

These are the end-to-end testable conditions that, taken together, mean the self-healing and autonomy mechanisms of JanusMaskEX are trustworthy.

| # | Exit condition (testable) | How to test | Closes |
|---|---|---|---|
| **X1** | A **malformed brief** (missing required sections) is rejected at intake, writes a JSON error report under `malformed_briefs/<slug>.json`, and triggers `brief_malformed` telemetry without a 24h park. | Author a brief missing the `# Non-Goals` heading; assert `brief_malformed` event; verify JSON error report is present; verify no `deterministic: true` park is written. | Gap 1 |
| **X2** | **External EDIT leaves** resolve files relative to the correct target root when `working_dir` is stamped, bypassing `missing_wiring_oracle` false-positives. | Validate an external EDIT brief containing a target root; assert that `_is_module_creating` returns `False` and validation succeeds. | Gap 1.5 |
| **X3** | **Single-agent promotion** successfully rescues tasks when only one agent is AST-valid, preventing valid code from being discarded. | synthesis with Agent A producing invalid AST (quote-escape failure) and Agent B producing valid AST; assert task is promoted. | Gap 1.2 / Intervention A |
| **X4** | A **withdrawn brief** (removed from allowlist or deleted) has its tasks in `blocked/` quarantined automatically, preventing further executions. | Place task in `blocked/`; remove brief from allowlist; run daemon loop; assert task is moved to `blocked/withdrawn/` and `blocked_task_withdrawn` is emitted. | Gap 2 |
| **X5** | The daemon **monitors harness drift** and automatically restarts itself cleanly on HEAD advances or harness code modifications. | Commit a minor harness modification; verify the daemon process terminates cleanly and the supervisor respawns it. | Gap 3 |
| **X6** | Non-auto-approvable **trust-core edits** write to `decisions_pending/<task_id>.json` and emit `trustcore_decision_required` instead of looping `auto_commit_failed` silently. | Submit a correct patch for `orchestrator.py`; verify task enters pending state, writes pending ticket, and raises telemetry event. | Gap 4 |
| **X7** | **Inactivity watchdog** re-escalates on a loop instead of one-shot, and self-heal workers carry targeted `files_touched` preventing dispatch deadlocks. | Force stuck state; verify watchdog re-escalates on the interval; assert self-heal tasks do not block other dispatches. | Gap 5 |
| **X8** | **Ceiling exhaustions** (sensitive auto-approve and self-heal runaway) emit loud alerts and pending decisions rather than silently failing closed. | Exhaust the auto-approve count; verify that subsequent sensitive tasks emit `auto_approve_ceiling_exhausted` and create pending tickets. | Gap 7, Gap 8 |
| **X9** | **Corrective self-heal briefs** are surfaced in the WebUI/idle telemetry, and auto-promote operates in a closed loop when enabled. | Trigger self-heal; verify brief is exposed to operator status queries; verify closed-loop auto-promotion when configured. | Gap 9 |
| **X10** | **Disk space preflight** detects low storage, pauses dispatch, and emits `low_disk` before OSErrors occur. | Simulate low disk space; assert daemon pauses dispatch and writes `low_disk` event. | Gap 10 |
| **X11** | **Awaiting-decision timeouts** under unattended runs trigger configurable fallback paths rather than hard 30-minute blocks. | Enable require_approval; simulate unattended run; verify worker resolves timeout according to config. | Gap 11 |
| **X12** | **Git rollback failures** write `operator_review/<task_id>.json` and halt auto-push, preventing unverified commits from escaping. | Force rollback failure; verify `rollback_failed_operator_review` event is written and auto-push is blocked. | Gap 12 |

---

## 3. Traceability matrix (gap → contract → deliverable → primary oracle)

| Gap / Issue | Contract | Primary deliverable | Primary testable condition |
|---|---|---|---|
| **Gap 1.5 / Intervention C** | P0.1 | `plan_validator.py`, `brief_loader.py` working_dir stamp | X2: External EDIT files resolve target root, bypassing `missing_wiring_oracle` |
| **Gap 1.2 / Intervention A** | P0.2 | `orchestrator_worker.py` single-agent promotion | X3: Single AST-valid agent promotes, no discard on Claude quote failure |
| **Toolchain / Intervention E** | P0.3 | provision target environment packages (z3, tree-sitter) | X2/Toolchain: Target Python environment has z3 and tree-sitter importable |
| **GAP 1** | P1.1 | `autowork_daemon.py` malformed brief path | X1: Malformed brief writes JSON error and does not write 24h park marker |
| **GAP 2** | P1.2 | `autowork_daemon.py::_retry_blocked_tasks` cleanup | X4: Withdrawn tasks are quarantined, `blocked_task_withdrawn` emitted |
| **GAP 9** | P1.3 | `autowork_daemon.py` self-heal promotion visibility | X9: WebUI pending promotion list, `selfheal_auto_promote` closes loop |

---

## 4. Per-contract deliverables & testable conditions

### WAVE 0 — immediate pipeline & toolchain fixes

---

#### P0.1 — `g1.5_working_dir_stamp`  ◐ (RED oracle landed `d2f3603`; impl ☐)
**Gap:** Gap 1.5 · **working_dir:** JanusMaskEX · **meta_task_type:** `harness_self_fix`
**Intent:** Ensure that `collect_agent_draft` stamps the brief's `working_dir` on the draft before validation, allowing `plan_validator.py` to resolve files against the actual external target root instead of default `PROJECT_ROOT`, preventing false-positive `missing_wiring_oracle` blocks on external EDIT tasks.
**Deliverables:**
- `harness/planner/plan_validator.py` — ensure `wd = plan.get('working_dir')` resolves correctly, and if not present, check draft-level metadata.
- `harness/planner/collect_agent_draft` (or adjacent files) — ensure `working_dir` from the brief is explicitly propagated to the drafted plan.
**Tasks (leaves):**
- T1: Propagate `working_dir` from brief loader into planner draft.
- T2: Update `plan_validator.py::_is_module_creating` to correctly consume the target root.
- T3: Oracle (tests/harness/test_working_dir_stamp.py).
**Testable conditions (RED→GREEN):**
- Given an external brief editing an existing file in `/home/xnihil0zer0/NobleGreedv2` that does not exist in JanusMask, `_is_module_creating` returns `False` (RED today: returns `True` and raises `missing_wiring_oracle`).
- Stamped `working_dir` is present in the plan JSON before validation.
**Wire-up:** Planner CLI and plan validator must consume the stamped working_dir.
**Dependencies:** None.
**Operator gate:** Auto-approve allowed.
**Status:** ◐ (RED oracle landed, impl pending).

---

#### P0.2 — `single_agent_rescue`  ☐
**Gap:** Gap 1.2 · **working_dir:** JanusMaskEX · **meta_task_type:** `harness_self_fix`
**Intent:** Make `single_agent_promotion_ceiling` functional. Set the ceiling to 1 (or allow the retry counter to reach the ceiling of 3 for deterministic failures) so that when one agent fails AST synthesis (e.g. Claude quote escaping issues) but the other agent passes, the valid candidate is promoted and rescues the task.
**Deliverables:**
- `harness/config.yaml` — set `single_agent_promotion_ceiling` default to 1 (or update retry logic).
- `harness/orchestrator_worker.py::_single_agent_promotion_decision` — ensure that consecutive failures check aligns with the budget, and emit the promotion warning to the operator surface (or WebUI).
**Tasks (leaves):**
- T1: Align the promotion ceiling in configuration and budget checks.
- T2: Surface non-sensitive promotions to the operator (via telemetry and `state/control/decisions_pending/`).
- T3: Oracle (tests/harness/test_single_agent_promotion.py).
**Testable conditions (RED→GREEN):**
- A task where Agent A fails AST parse (e.g. SyntaxError from unescaped docstrings) and Agent B produces valid code: the task is promoted on the first attempt with a `single_agent_promoted` status (RED today: task gets blocked with `synthesis_or_ast_failed` and is marked `.exhausted` without promotion).
- Telemetry event `single_agent_promoted` is emitted.
**Wire-up:** `orchestrator_worker.py` must execute this decision path.
**Dependencies:** None.
**Operator gate:** Auto-approve allowed.
**Status:** ☐ not started.

---

#### P0.3 — `provision_ngv2_toolchain`  ☐
**Gap:** Gap 1.6 · **working_dir:** JanusMaskEX · **meta_task_type:** `harness_plumbing`
**Intent:** Install the required target dependencies (`z3-solver>=4.16` and `tree-sitter>=0.25` plus python language bindings) in the execution environment so that the solver-based and tree-sitter verification gates can execute rather than failing or skipping.
**Deliverables:**
- Setup scripts or configuration updates to install `z3-solver` and `tree-sitter` inside the target venv.
**Tasks (leaves):**
- T1: Script / command to install required modules inside target venv.
- T2: Verification checks to assert the imports succeed.
**Testable conditions (RED→GREEN):**
- Running `python -c "import z3; import tree_sitter"` inside the target environment succeeds without `ModuleNotFoundError` (RED today: raises `ModuleNotFoundError`).
**Wire-up:** Target verification commands must run with this environment.
**Dependencies:** None.
**Operator gate:** None.
**Status:** ☐ not started.

---

### WAVE 1 — reliability & autonomy hygiene

---

#### P1.1 — `malformed_brief_telemetry`  ☐
**Gap:** Gap 1 · **working_dir:** JanusMaskEX · **meta_task_type:** `harness_self_fix`
**Intent:** Stop labeling brief validation failures as "planner hallucinations" and parking them for 24 hours. Pre-validate briefs in the daemon or check the exit status of the planner CLI. On brief load failure, write a detailed JSON error to `malformed_briefs/<slug>.json` and emit a `brief_malformed` telemetry event. Do not write a `deterministic: true` park marker.
**Deliverables:**
- `harness/autowork_daemon.py` — pre-validate briefs using `load_brief` before launching the planner subprocess, or handle the specific exit code (e.g., exit code 4) representing `BriefValidationError`.
- `state/control/autowork/malformed_briefs/` directory to store detailed error reports.
**Tasks (leaves):**
- T1: Integrate brief validation in `autowork_daemon.py` before planning.
- T2: Add exit code handling to the planner CLI.
- T3: Write detailed validation JSON files and emit `brief_malformed` event.
- T4: Oracle (tests/harness/test_malformed_brief_handling.py).
**Testable conditions (RED→GREEN):**
- Placing a brief with a missing required section (e.g., no `## Non-Goals` heading) triggers `brief_malformed` telemetry and writes validation details to `malformed_briefs/<slug>.json.`.
- No `deterministic: true` park is written; editing the brief file clears the error and allows immediate re-planning (RED today: writes a 24h park marker, labeling it as a generic hallucination).
**Wire-up:** Daemon loop must use this check.
**Dependencies:** None.
**Operator gate:** Auto-approve allowed.
**Status:** ☐ not started.

---

#### P1.2 — `blocked_retry_hygiene`  ☐
**Gap:** Gap 2 · **working_dir:** JanusMaskEX · **meta_task_type:** `harness_self_fix`
**Intent:** Prevent withdrawn briefs' tasks from continuing to execute from `state/tasks/blocked/` indefinitely. In `_retry_blocked_tasks`, verify that the task's parent brief is still allowlisted and that the brief file exists on disk. If not, quarantine the task to `state/tasks/blocked/withdrawn/` and emit `blocked_task_withdrawn`.
**Deliverables:**
- `harness/autowork_daemon.py::_retry_blocked_tasks` — implement checking of parent brief allowlist status and file existence.
- Quarantine folder layout under `state/tasks/blocked/withdrawn/`.
**Tasks (leaves):**
- T1: Resolve task provenance back to the brief slug in `_retry_blocked_tasks`.
- T2: Check allowlist and file existence; quarantine when invalid.
- T3: Emit `blocked_task_withdrawn` telemetry.
- T4: Oracle (tests/harness/test_blocked_retry_hygiene.py).
**Testable conditions (RED→GREEN):**
- Given a task in `state/tasks/blocked/` whose brief slug is removed from the allowlist or deleted, the retry manager quarantines the task file to `blocked/withdrawn/` and writes `blocked_task_withdrawn` to the progress ledger (RED today: the task is re-staged and re-dispatched up to `max_attempts`).
**Wire-up:** Daemon's iteration retry loop must execute this hygiene check.
**Dependencies:** None.
**Operator gate:** Auto-approve allowed.
**Status:** ☐ not started.

---

#### P1.3 — `selfheal_promotion_visibility`  ☐
**Gap:** Gap 9 · **working_dir:** JanusMaskEX · **meta_task_type:** `harness_self_fix`
**Intent:** Surface corrective self-heal briefs awaiting promotion clearly to the operator in the WebUI/idle telemetry, and ensure that `selfheal_auto_promote` is fully respected throughout the promotion path to close the autonomy loop for self-healing.
**Deliverables:**
- `harness/autowork_daemon.py` — integrate `selfheal_auto_promote` config check.
- Telemetry and status reporting enhancements to list pending self-heal promotions.
**Tasks (leaves):**
- T1: Thread `selfheal_auto_promote` configuration option.
- T2: Expose pending self-heal briefs to operator status queries.
- T3: Oracle (tests/harness/test_selfheal_promotion.py).
**Testable conditions (RED→GREEN):**
- When `selfheal_auto_promote` is enabled, a self-heal corrective brief is auto-promoted without operator intervention.
- When disabled, the brief is listed in the pending promotion telemetry, and does not block the dispatch queue (RED today: sits in a silent, invisible state awaiting allowlisting).
**Wire-up:** Daemon's brief promotion loop must use this logic.
**Dependencies:** None.
**Operator gate:** Auto-approve allowed.
**Status:** ☐ not started.


---

## 4. Per-contract deliverables & testable conditions (Waves 2, 3, 4 & Capstone)

> Each contract specifies: **Intent · Deliverables · Tasks (leaves) · Testable conditions (oracle) · Wire-up · Dependencies · Operator gate · Status.**

### WAVE 2 — Daemon resilience & state containment

#### P2.1 — `daemon_autorestart_drift` ☐
**Gap:** GAP 3 (Daemon caches harness code at startup; landed fixes inert until manual restart) · **working_dir:** JanusMaskEX · **meta_task_type:** `harness_self_fix`
**Intent:** Automatically restart the autowork daemon when harness code or config files change on disk, ensuring that self-healing and harness fixes become active immediately without human intervention.
**Deliverables:**
- `harness/autowork_daemon.py` — add a git HEAD SHA and file modification time check loop at the top of the main `run_daemon` iteration. If drift is detected, call `_drain_running` and `sys.exit(0)` with a clear restart signal.
- `scripts/run-autowork.sh` — update the supervising script to check if the daemon's exit was due to code drift, and if so, bypass the exponential backoff to restart the process immediately with the new code.
**Tasks:**
- T1: Implement the harness file hashing/git SHA monitor in `harness/autowork_daemon.py`.
- T2: Wire the monitor into the daemon loop to trigger a graceful drain and `sys.exit(0)` on drift.
- T3: Update the `run-autowork.sh` supervisor to handle code-drift exits and perform immediate restart.
- T4: (Oracle) `tests/harness/test_daemon_autorestart.py` verifying detection and shutdown behavior.
**Testable conditions (RED→GREEN):**
- Simulating a harness change (e.g., touch `harness/autowork_daemon.py`) causes the daemon to exit within `poll_interval_sec` with exit code `0` (RED: daemon ignores the change and continues running stale memory).
- The daemon writes a `harness_changed_restart` event to `impl_progress.jsonl`.
- The supervisor restarts the process immediately without triggering the crash backoff guard.
**Wire-up:** Plumbed into `autowork_daemon.py::run_daemon` main iteration loop.
**Dependencies:** None.
**Operator gate:** Sensitive path (`harness/autowork_daemon.py`) — requires a pre-authorized decision file under `state/control/decisions/`.

#### P2.2 — `watchdog_rearm_files` ☐
**Gap:** GAP 5 (Inactivity watchdog fires once, and self-heal task deadlocks all dispatch) · **working_dir:** JanusMaskEX · **meta_task_type:** `harness_self_fix`
**Intent:** Re-arm the inactivity watchdog periodically while the system remains stuck, and scope self-heal tasks so they do not conflict with independent worker tasks.
**Deliverables:**
- `harness/autowork_daemon.py::_check_inactivity_watchdog` — track the last escalation time and allow re-escalating every N minutes (e.g. 30 minutes) under a bounded budget.
- `harness/autowork_daemon.py::can_run_parallel` — exempt self-heal tasks with empty/dummy `files_touched` from the conservative conflict rule, or supply self-heal tasks with a narrow dummy path.
**Tasks:**
- T1: Implement periodic watchdog re-arming in `_check_inactivity_watchdog`.
- T2: Modify `can_run_parallel` or self-heal task definition to prevent blocking the entire queue.
- T3: (Oracle) Verify watchdog re-arm and parallel execution of independent tasks alongside self-heals.
**Testable conditions (RED→GREEN):**
- When stuck, the watchdog emits multiple `inactivity_watchdog_triggered` events spaced 30 minutes apart (RED: fires exactly once and goes silent).
- A spawned self-heal task is dispatched and runs in parallel with a non-conflicting task, rather than blocking the queue (RED: empty `files_touched` blocks all dispatches).
**Wire-up:** Plumbed into the daemon's stuck detector and task prioritization logic.
**Dependencies:** None.
**Operator gate:** Sensitive path.

#### P2.3 — `quarantine_persistence` ☐
**Gap:** GAP 6 (Quarantined tasks have no recovery and circuit-breaker counters reset on restart) · **working_dir:** JanusMaskEX · **meta_task_type:** `harness_self_fix`
**Intent:** Persist the dispatch loop-spin circuit-breaker counters to disk to survive daemon restarts, and provide automated escalation or alerts for quarantined tasks.
**Deliverables:**
- `harness/autowork_daemon.py` — serialize the global `_dispatch_timestamps` to `state/control/autowork/dispatch_counts.json` on changes, and load it at startup.
- `harness/autowork_daemon.py` — add a monitoring step that detects files in `tasks/quarantine/` and automatically generates a corrective self-heal brief or writes a loud operator action item.
**Tasks:**
- T1: Add persistence logic for `_dispatch_timestamps` mapping.
- T2: Build the quarantine scanner and escalation event emitter.
- T3: (Oracle) Test dispatch spin across daemon restarts and verify quarantine alert output.
**Testable conditions (RED→GREEN):**
- Rapidly dispatching a failing task, restarting the daemon, and dispatching it again triggers the circuit breaker and quarantines the task (RED: restart wipes memory, allowing infinite spins).
- Moving a task to quarantine writes a `quarantine_pending` file to `state/control/autowork/operator_actions/` and logs a `quarantined_task_pending` event.
**Wire-up:** Plumbed into `autowork_daemon.py` dispatch limiters.
**Dependencies:** None.
**Operator gate:** Sensitive path.

---

### WAVE 3 — Centralized operator alert surface & ceiling hardening

#### P3.1 — `never_auto_approve_pending` ☐
**Gap:** GAP 4 (Trust-core harness files can never be auto-approved, stalling silently) · **working_dir:** JanusMaskEX · **meta_task_type:** `harness_self_fix`
**Intent:** Expose trust-core auto-approve blocks as loud, pending operator action items rather than silent, looping `auto_commit_failed` retries.
**Deliverables:**
- `harness/orchestrator.py` — when a task touches a `_NEVER_AUTO_APPROVE` path, instead of looping failed commits, write a pending decision request containing the diff and reason to `state/control/decisions_pending/<task_id>.json`.
- `harness/orchestrator.py` — emit a `trustcore_decision_required` telemetry event.
**Tasks:**
- T1: Add decision-pending file writer on trust-core block in `orchestrator.py`.
- T2: Route the task state to yield/wait for the decision file rather than retrying to exhaustion.
- T3: (Oracle) Verify pending file creation and telemetry event on a simulated trust-core change.
**Testable conditions (RED→GREEN):**
- A commit editing `harness/orchestrator.py` generates `state/control/decisions_pending/<task_id>.json` containing the proposed diff (RED: silently fails commit and loops `auto_commit_failed`).
- The ledger records a `trustcore_decision_required` event.
**Wire-up:** Plumbed into `orchestrator.py::_auto_approve_sensitive_eligible`.
**Dependencies:** None.
**Operator gate:** Gated core file (`orchestrator.py`).

#### P3.2 — `sensitive_ceiling_exhausted` ☐
**Gap:** GAP 7 (Sensitive auto-approve ceiling exhausts silently, causing later fixes to fail closed) · **working_dir:** JanusMaskEX · **meta_task_type:** `harness_self_fix`
**Intent:** Surface sensitive auto-approve ceiling exhaustion as a loud, actionable operator item, and decay the counter upon manual integration or push.
**Deliverables:**
- `harness/orchestrator.py` — when the ceiling is reached and blocks a commit, emit `auto_approve_ceiling_exhausted` and write an action file to `decisions_pending/`.
- `harness/autowork_daemon.py` — automatically reset the counter in `auto_approve_count.json` after a manual git push or integrate.
**Tasks:**
- T1: Add telemetry and decision-pending file on ceiling exhaustion.
- T2: Add automatic count decay/reset on manual push or integration.
- T3: (Oracle) Test ceiling warning and post-push reset.
**Testable conditions (RED→GREEN):**
- Crossing the sensitive auto-approve ceiling triggers an `auto_approve_ceiling_exhausted` event and writes to `decisions_pending/` (RED: silently fails to auto-commit).
- A manual push/integrate action resets `auto_approve_count.json` back to 0.
**Wire-up:** Integrated into `orchestrator.py` and daemon git hooks.
**Dependencies:** P3.1.
**Operator gate:** Sensitive paths.

#### P3.3 — `selfheal_runaway_decay` ☐
**Gap:** GAP 8 (Self-heal runaway ceiling is operator-reset-only, dropping all further self-heals) · **working_dir:** JanusMaskEX · **meta_task_type:** `harness_self_fix`
**Intent:** Decay the self-heal runaway counter on successful runs and alert the operator loudly when the ceiling is tripped.
**Deliverables:**
- `harness/autowork_daemon.py` — decay the count in `runaway_ceiling.json` on successful integrations, or reset it on a rolling 24-hour time window.
- `harness/autowork_daemon.py` — when tripped, write an operator alert to `operator_actions/selfheal_tripped.json` and emit `runaway_ceiling_tripped`.
**Tasks:**
- T1: Implement decay/rolling window logic for `runaway_ceiling.json`.
- T2: Add loud operator alerts and telemetry on tripping the ceiling.
- T3: (Oracle) Verify counter decay and trip alerts.
**Testable conditions (RED→GREEN):**
- Tripping the ceiling of 50 writes `operator_actions/selfheal_tripped.json` and emits `runaway_ceiling_tripped` (RED: silently drops all subsequent self-heals).
- Successful integrations reduce the counter in `runaway_ceiling.json`.
**Wire-up:** Plumbed into daemon self-heal escalation logic.
**Dependencies:** None.
**Operator gate:** Sensitive path.

---

### WAVE 4 — Operational safety, configuration & parsing

#### P4.1 — `disk_space_preflight` ☐
**Gap:** GAP 10 (No disk-space preflight; ENOSPC degrades into swallowed OSErrors and silent stall) · **working_dir:** JanusMaskEX · **meta_task_type:** `harness_self_fix`
**Intent:** Implement disk-space checking before each daemon iteration to prevent state corruption under out-of-disk conditions.
**Deliverables:**
- `harness/autowork_daemon.py` — add a preflight check using `shutil.disk_usage`. If free space on the state partition drops below 500 MB, pause task dispatch.
- Write a `low_disk.json` action file and emit a `low_disk_space` telemetry event.
**Tasks:**
- T1: Implement disk preflight check in daemon loop.
- T2: Wire task-dispatch pausing and telemetry alert on low disk space.
- T3: (Oracle) Test low-disk simulation and dispatch pausing.
**Testable conditions (RED→GREEN):**
- Simulating low disk space causes the daemon to refuse to dispatch tasks, write `low_disk.json`, and emit `low_disk_space` (RED: daemon continues and fails silently with swallowed OSErrors).
- Dispatch resumes automatically when disk space is freed.
**Wire-up:** Daemon main loop.
**Dependencies:** None.
**Operator gate:** Sensitive path.

#### P4.2 — `timeout_decision_config` ☐
**Gap:** GAP 11 (HITL `await_decision` timeout causes 30-min worker blocks and silent rejections) · **working_dir:** JanusMaskEX · **meta_task_type:** `harness_self_fix`
**Intent:** Avoid long worker blocks during unattended runs by detecting operator presence and making timeout behavior configurable.
**Deliverables:**
- `harness/control_gate.py` — check for operator heartbeat or WebUI activity; if absent (unattended), bypass the 30-minute block and execute a configured fallback action.
- `harness/config.yaml` — add `control.unattended_timeout_action` setting.
**Tasks:**
- T1: Add operator presence detection to `control_gate.py`.
- T2: Wire configurable timeout fallback actions and short-circuits.
- T3: (Oracle) Verify immediate short-circuiting under unattended status.
**Testable conditions (RED→GREEN):**
- In unattended mode, an approval request resolves immediately to the fallback action (e.g. reject) within 5 seconds (RED: blocks the worker for 30 minutes).
- Startup emits `approval_required_unattended` if configuration is active.
**Wire-up:** Integrated into `control_gate.py::await_decision`.
**Dependencies:** None.
**Operator gate:** Sensitive path.

#### P4.3 — `rollback_failure_telemetry` ☐
**Gap:** GAP 12 (Rollback failures leave the worktree inconsistent with only a log line) · **working_dir:** JanusMaskEX · **meta_task_type:** `harness_self_fix`
**Intent:** Track git rollback and stash failures, alert the operator, and block auto-pushes to prevent bad commits from reaching origin.
**Deliverables:**
- `harness/orchestrator.py` — capture rollback and stash failures, write `state/control/autowork/operator_review/<task_id>.json`.
- Emit `rollback_failed_operator_review` and disable auto-push while a review is pending.
**Tasks:**
- T1: Capture exceptions on rollback/stash sites and write operator review file.
- T2: Block auto-push while review files are present.
- T3: (Oracle) Verify review file creation and push blocking on forced rollback failure.
**Testable conditions (RED→GREEN):**
- Triggering a git conflict during rollback creates `operator_review/<task_id>.json` and blocks subsequent auto-pushes (RED: logs an error and potentially pushes inconsistent worktree).
- Telemetry records `rollback_failed_operator_review`.
**Wire-up:** Plumbed into orchestrator's git execution blocks.
**Dependencies:** None.
**Operator gate:** Gated core file (`orchestrator.py`).

#### P4.4 — `triple_quote_patch_wire` ☐
**Gap:** Structural (Embedded triple-quote fragility in `__JANUSMASK_PATCHES__` syntax parsing) · **working_dir:** JanusMaskEX · **meta_task_type:** `harness_self_fix`
**Intent:** Introduce a non-embedded patch wire format (like base64 encoding or sidecar file reference) to eliminate AST syntax errors caused by quote-nesting.
**Deliverables:**
- `harness/git_integration.py` — update `_parse_patches` to support a new patch representation that avoids literal embedding of triple quotes.
- `harness/rebuild/task.py` — update prompts and template plans to direct synthesis agents to use the new wire format.
**Tasks:**
- T1: Implement base64 decoding and sidecar parser in `_parse_patches`.
- T2: Update task planning and prompts to utilize the new format.
- T3: (Oracle) Verify parsing of nested triple-quotes without raising `SyntaxError`.
**Testable conditions (RED→GREEN):**
- An agent patch containing complex triple-quotes successfully parses and applies using the new format (RED: raises `SyntaxError` and fails AST validation).
- Fallback parsing for the standard format continues to function.
**Wire-up:** Plumbed into patch application and task generation logic.
**Dependencies:** None.
**Operator gate:** Sensitive file (`git_integration.py`).

---

### P-CAPSTONE — Autonomy & self-healing verification

#### P-CAPSTONE — `e2e_autonomy_acceptance` ☐
**working_dir:** JanusMaskEX · **meta_task_type:** `test_acceptance`
**Intent:** Program-level proof of full autonomy. Verifies that the daemon can run unattended, detect malformed briefs, handle low-disk space, surface trust-core blocks as action items, and block pushes on rollback failure.
**Testable conditions (RED→GREEN):**
- Run the daemon through a test harness simulating GAPs 1, 4, 10, and 12. Assert that:
  - Malformed briefs are correctly categorized and logged as `brief_malformed` (no hallucination noise).
  - Trust-core blocks write `decisions_pending/<task_id>.json`.
  - Low disk space pauses task dispatch.
  - Rollback failures halt auto-pushes.
  - All GAPs 1-12 exit conditions are met.
**Dependencies:** All core contracts (P0.1 to P4.4).
**Status note:** Until this capstone is GREEN, the system is BUILT, not DONE.

---

## 5. Cross-cutting acceptance gates

Every task submitted to the JanusMaskEX pipeline must clear the following validation gates:
1. **AST validity:** Code is parsed via `ast.parse` and must contain no syntax errors.
2. **Deterministic verification:** Code must pass its own `verification_command` (e.g. pytest).
3. **Pre-committed oracle:** The oracle must be RED before the implementation lands, and GREEN after.
4. **No-orphan module wiring:** Any new module must be reachable from a live root and verified by the wire-up gate.
5. **Decision file validation:** Sensitive paths require a matching decision file under `state/control/decisions/` to auto-commit.
6. **Negative Control Invariant:** The test oracle must include a negative control verifying that the failure condition is detected and blocked, and that benign/safe states are NOT falsely triggered or approved.

---

## 6. Risk / roadblock register

| Risk | Impact | Mitigation / watch |
|---|---|---|
| **Self-heal loops** | Tripping self-heal ceilings repeatedly could exhaust resources | Bounded decay resets the counter slowly; alerts operator loudly |
| **False positive low disk space** | Disk-space checks could pause the daemon on small partitions | Threshold is configurable; defaults to a safe 500 MB limit |
| **Config complexity of new patch format** | LLMs might struggle to write base64 or sidecar formats | Keep prompt instructions clear and simple; fallback to standard format remains supported |
| **Operator bottleneck** | Halting auto-push on rollback failures could block other workers | Expose the pending review files clearly in the WebUI/telemetry for fast response |
| **Heartbeat staleness** | Unattended detection could fail if WebUI heartbeat hangs | Heartbeat checks must be lightweight and fail-safe (defaults to unattended) |

---

## 7. Rollup & status ledger

| Contract | Gap | Shape | Briefs | Tasks (est.) | ∥ | Status | Landed (sha / date) |
|---|---|---|---:|---:|:---:|:---:|---|
| P0.1 malformed_brief_telemetry | Gap 1 | brief | 1 | 3 | serial | ☐ | |
| P0.2 withdrawn_brief_quarantine | Gap 2 | brief | 1 | 3 | serial | ☐ | |
| P1.1 single_agent_rescue_ceiling | Intervention A | brief | 1 | 3 | independent | ☐ | |
| P1.2 working_dir_draft_stamp | Intervention C | brief | 1 | 3 | independent | ☐ | |
| P1.3 selfheal_promotion_visibility | Gap 9 | brief | 1 | 3 | independent | ☐ | |
| P2.1 daemon_autorestart_drift | Gap 3 | brief | 1 | 4 | serial | ☐ | |
| P2.2 watchdog_rearm_files | Gap 5 | brief | 1 | 3 | independent | ☐ | |
| P2.3 quarantine_persistence | Gap 6 | brief | 1 | 3 | independent | ☐ | |
| P3.1 never_auto_approve_pending | Gap 4 | brief | 1 | 3 | serial | ☐ | |
| P3.2 sensitive_ceiling_exhausted | Gap 7 | brief | 1 | 3 | serial | ☐ | |
| P3.3 selfheal_runaway_decay | Gap 8 | brief | 1 | 3 | independent | ☐ | |
| P4.1 disk_space_preflight | Gap 10 | brief | 1 | 3 | independent | ☐ | |
| P4.2 timeout_decision_config | Gap 11 | brief | 1 | 3 | independent | ☐ | |
| P4.3 rollback_failure_telemetry | Gap 12 | brief | 1 | 3 | independent | ☐ | |
| P4.4 triple_quote_patch_wire | Intervention B | brief | 1 | 4 | independent | ☐ | |
| P-CAPSTONE e2e_autonomy_acceptance | e2e verification | brief | 1 | 5 | serial | ☐ | |

---

## 8. Deviations from the original plan & how the forward plan accounts for them

1. **Starvation of the single-agent promotion mechanism:** In the original design, the single-agent promotion ceiling was set to 3 while the deterministic retry budget was set to 1, making it mathematically impossible to reach the promotion ceiling. The forward plan resolves this in P1.1 by aligning the promotion ceiling with the retry budget.
2. **Redundant pause channels:** The pause state was previously split between the existence of the `pause` file and the `orchestrator.flag` setting. This has been corrected to check both flags and will be unified under a single authoritative pause mechanism.
3. **Stale commit lock deadlocks:** Stale git commit locks holding dead PIDs previously blocked task dispatch and caused inactivity watchdogs to cycle indefinitely. The forward plan implements automatic lock reclamation in the watchdog and terminal-state reapers (P2.2).
4. **Offline dependency resolution limitations (W3):** External targets failed offline validation due to sandbox network isolation. The forward plan addresses this by running dependency installs as a host subprocess with full network access prior to entering the sandbox.
5. **AST quote nesting fragility:** The use of Python AST parsing for symbol patches was highly sensitive to quote escaping. The forward plan introduces a non-embedded patch wire format (P4.4) to eliminate this structural parsing risk.
