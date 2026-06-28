# GHEI Visual Testing Pipeline Handoff Document

This document provides a comprehensive summary of the current session, technical guidelines, and instructions for the incoming agent to continue execution of the 10-round visual testing loop and visual optimization goal.

---

## 1. Project Status & Work Accomplished

### 1.1 Deliverables Met & Committed
- **Diagnostic REST API & Loop Hooks:** Implemented in `drizzlet/drizzlet_api.py` and `main.py`, verified via `tests/world/test_drizzlet_api.py`, and auto-committed to the target repository `/mnt/ai-data/Drizzlet/` by the JanusMaskEX pipeline.
- **Remote Push:** Pushed both repositories (`JanusMaskEX` and `Drizzlet`) to their respective public remote origins. 
  - `Drizzlet` was created and initialized at: `https://github.com/xnihil0zer0/Drizzlet.git`

### 1.2 Pipeline FSM Coordinator & Monitoring Support
- **Visual Test Coordinator (`_autowork_scratch/ghei_visual_test_runner.py`):** Implemented an automated runner implementing the GHEI pipeline FSM state transitions (`ST_EXPERIMENT_SETUP`, `ST_EXPERIMENT_RUN`, `ST_ANALYSIS`, `ST_BACKTRACK`, `ST_INTEGRATION`). It spins up `Xvfb` and `fluxbox` (display `:101`), runs Drizzlet, performs drag input injections on the Scolopendrid active ragdoll, captures video frames, compiles a 3x3 contact sheet, queries Gemini 3.5 Flash via the `agy` vision client, and runs the backtracking `RemediationEngine`.
- **Oversight Monitor Update (`_autowork_scratch/oversight_monitor.py`):** Dispatched a subagent to add full FSM event tracking to `oversight_monitor.py` (`ghei_state_transition`, `ghei_backtrack_retry`, `ghei_critique`), exporting stats directly to `_autowork_scratch/oversight_snapshot.json`.

---

## 2. Identified Blocker: FFmpeg Select Filter Comma Bug

During the initial execution of the visual testing loop, a critical bug was encountered in the `harness/media_manager.py` contact sheet generation function:
- **Symptom:** FFmpeg filter graph setup fails with:
  ```
  Missing ')' or too many args in 'mod(n'
  Error reinitializing filters!
  ```
- **Root Cause:** In `harness/media_manager.py:241`, the filter string is:
  ```python
  filter_str = f'select=not(mod(n,{N})),scale={width}:{height},tile=3x3'
  ```
  Because the select filter expression `not(mod(n,N))` contains a raw comma, FFmpeg parses it as a filter option separator, splitting it into `select=not(mod(n` and `33))`, which is syntactically invalid.
- **Fix:** The filter expression must be quoted so FFmpeg parses it as a single option value:
  ```python
  filter_str = f"select='not(mod(n,{N}))',scale={width}:{height},tile=3x3"
  ```

### 2.1 Adversarial Verification Result
An adversarial audit script [adversarial_audit_ffmpeg.py](file:///home/xnihil0zer0/AI-Data/JanusMaskEX/_autowork_scratch/adversarial_audit_ffmpeg.py) was written and executed to verify the bug:
```bash
python3 _autowork_scratch/adversarial_audit_ffmpeg.py
```
**Output:**
```
Generating a test video of 10s...
Attempting to run generate_contact_sheet...
AUDIT FAILURE (REPRODUCED): generate_contact_sheet failed with exception:
FFmpeg contact sheet generation failed: ...
Missing ')' or too many args in 'mod(n'
```
This failure must be resolved by submitting a task brief to fix `harness/media_manager.py` before executing the 10-round visual test.

---

## 3. Next Steps & Handoff Action Plan

### Step 1: Submit and Allowlist the Fix Brief
1. Create a task brief `brief_hooks_fix_ffmpeg_contact_sheet_comma_bug.md` to patch `harness/media_manager.py` at line 241.
2. Add its slug to `state/control/autowork/auto_promote.allowlist`.
3. Let the JanusMaskEX daemon auto-commit the fix.

### Step 2: Test & Launch the 10-Round Visual testing Loop
1. Run the oversight monitor in the background to log FSM states:
   ```bash
   MON_SLUGS=drizzlet_visual_testing_api MON_TASKS=drizzlet-visual-testing-api-oracle MON_MAX_SECS=3600 MON_POLL=5 PYTHONPATH=. python3 _autowork_scratch/oversight_monitor.py
   ```
2. Execute the visual test runner script:
   ```bash
   python3 _autowork_scratch/ghei_visual_test_runner.py
   ```
3. Use the `/goal` slash command in the user chat interface to request long-running, thorough oversight for the 10 visual testing rounds.

### Step 3: Back Off Check-In Timers
- Back off checking on background tasks using `schedule` timers:
  - First check-in: 5 minutes.
  - Second check-in: 15 minutes.
  - Avoid busy-polling the `status` commands.

---

## 4. Oversight Rules & Operational Guardrails

- **Oversight Monitor:** Never loop on task status queries. Rely strictly on `_autowork_scratch/oversight_snapshot.json` or background `schedule` timers.
- **Context Window Preservation:** Be maximally efficient with codebase reads and writes. Use precise `StartLine` and `EndLine` parameters with `view_file` to keep token counts low.
- **Adversarial Bug Rules:** Any pipeline or harness blocker encountered must first be verified with a scripted analytic script (like `adversarial_audit_ffmpeg.py`) before a bugfix brief is written and submitted.
- **Sub-Agent Dispatch:** For complex research tasks or pipeline debugging, spawn a parallel `self` subagent via `invoke_subagent` to preserve the parent conversation context length.
