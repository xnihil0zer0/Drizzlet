# Drizzlet Visual Testing Loop — Implementation Plan

This document presents the implementation plan for integrating a closed-loop, headless visual testing framework for **Drizzlet** using the **JanusMaskEX GHEI Pipeline** and **Gemini 3.5 Flash** (via the authenticated `agy` CLI).

---

## 1. Executive Summary & Paradigm Shift

To transition Drizzlet from standard static assertions to full visual and behavioral verification, we establish a closed-loop visual testing framework. Instead of predicting layout offsets or hardcoding image assertions, this plan implements a dynamic loop:
1. **Headless Execution:** Run Drizzlet inside an isolated X Virtual Framebuffer (`Xvfb`) in the Bubblewrap sandbox.
2. **Diagnostic REST API:** Query Drizzlet's internal physics/state variables and programmatically inject inputs (clicks, keypresses, drags) via a thread-safe background server.
3. **Screencasting & Tiling:** Record gameplay frames as a crash-resilient fragmented MP4 video, then tile them into a single 3x3 contact sheet.
4. **Multimodal Analysis:** Pass the contact sheet and design specifications to Gemini 3.5 Flash using a dynamic prompt generator.
5. **Backtracking Remediation:** Parse Gemini's structured JSON critique, automatically adjust simulation parameters on visual failures, and rerun the test.

---

## 2. Headless GUI & Sandbox Environment Setup

An adversarial audit of the Bubblewrap sandbox mounts and local OS dependencies identified several gaps that must be bridged:

### 2.1 OS Package Requirements
The host system must be provisioned with missing window-management and video-transcoding binaries. Run the following command on the host:
```bash
sudo apt-get update && sudo apt-get install -y fluxbox ffmpeg
```
*(Installing `ffmpeg` automatically installs `ffprobe` and includes `x11grab` support).*

### 2.2 Client-Side Software Rendering
Because the Bubblewrap container isolates hardware-accelerated GPU device nodes (like `/dev/nvidia*`), Mesa client drivers will crash with GLX context errors (`X_GLXCreateContext`) when executing Pygame. 
* **Fix:** Force client-side software rendering (`swrast`) inside the sandbox by adding `LIBGL_ALWAYS_SOFTWARE=1` to the environment block returned by `_build_agent_env` in `harness/orchestrator.py`:
  ```python
  env["LIBGL_ALWAYS_SOFTWARE"] = "1"
  ```

### 2.3 Environment Ordering Correction
To prevent sandboxed processes from inheriting the host display and crashing, the orchestration runner must initialize the slot environment variable **before** building the jail command arguments:
```python
# Correct ordering:
os.environ["JANUSMASK_AGY_SLOT"] = str(slot_id)
jail_argv = agent_jail.build_jail_argv(..., display=f":{100 + slot_id}")
```

### 2.4 Audio Mount & Sandbox Isolation
Exposing the host's `/dev/snd` hardware devices inside the Bubblewrap sandbox introduces security leaks. To allow `pygame.mixer` to initialize successfully without compromising containment:
* Bind-mount the user's PulseAudio and Pipewire Unix socket directories under the sandboxed `XDG_RUNTIME_DIR`:
  ```bash
  --bind /run/user/<uid>/pulse /run/user/<uid>/pulse
  --bind /run/user/<uid>/pipewire-0 /run/user/<uid>/pipewire-0
  ```
This routes sound dynamically over the software audio socket.

---

## 3. Drizzlet-JanusMaskEX API Architecture

Pygame operates on a single-threaded rendering loop. To integrate a REST/HTTP server without introducing thread-safety race conditions or screen stutters, we employ a decoupled, thread-safe architecture:

```mermaid
sequenceDiagram
    autonumber
    participant JM as JanusMaskEX (Headless Test Harness)
    participant HTTP as HTTP Server Thread (Drizzlet API)
    participant Lock as Shared State Lock
    participant Queue as Pygame Event Queue (Thread-Safe)
    participant Main as Main Rendering Thread (Drizzlet Loop)

    Note over Main, Lock: End of frame: Update State
    Main->>Main: Serialize State to JSON String
    Main->>Lock: Acquire Lock
    Main->>Lock: Write JSON String Snapshot
    Main->>Lock: Release Lock

    %% GET STATE
    Note over JM, HTTP: Query State
    JM->>HTTP: GET /api/state
    HTTP->>Lock: Acquire Lock
    Lock-->>HTTP: Read JSON String Snapshot
    HTTP->>Lock: Release Lock
    HTTP-->>JM: 200 OK (JSON State)

    %% POST INPUT
    Note over JM, HTTP: Inject User Input
    JM->>HTTP: POST /api/input {event_type: "click", pos: [100, 150]}
    HTTP->>Queue: pygame.event.post(MOUSEBUTTONDOWN)
    HTTP->>Queue: pygame.event.post(MOUSEBUTTONUP)
    HTTP-->>JM: 202 Accepted

    Note over Queue, Main: Next Frame: Process Events
    Queue-->>Main: pygame.event.get() contains MOUSEBUTTONDOWN/UP
    Main->>Main: Handle click event in game logic
```

### 3.1 Zero-Dependency HTTP Server (`drizzlet_api.py`)
This server runs on a background thread in the Pygame process and interfaces with the event queue. To avoid dictionary mutation races and lock contention during large state dumps, the main thread pre-serializes the snapshot:

```python
import json
import time
import threading
import http.server
import urllib.parse
import pygame

class SharedGameState:
    def __init__(self):
        self.lock = threading.Lock()
        self.serialized_state = "{}"
        self.restart_requested = False

    def update_snapshot(self, new_state_dict):
        """Called by the main thread. Pre-serializes state to avoid lock contention."""
        serialized = json.dumps(new_state_dict)
        with self.lock:
            self.serialized_state = serialized

    def get_snapshot(self):
        """Called by the background HTTP thread. Sub-microsecond execution."""
        with self.lock:
            return self.serialized_state

class DiagnosticAPIServer(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    shared_state = None

    def log_message(self, format, *args):
        pass

    def send_json_response(self, status_code, payload):
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(payload).encode('utf-8'))

    def do_GET(self):
        if urllib.parse.urlparse(self.path).path == '/api/state':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(self.shared_state.get_snapshot().encode('utf-8'))

    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        try:
            payload = json.loads(post_data.decode('utf-8'))
        except json.JSONDecodeError:
            self.send_json_response(400, {"error": "Invalid JSON"})
            return

        path = urllib.parse.urlparse(self.path).path
        if path == '/api/input':
            self.handle_input_injection(payload)

    def handle_input_injection(self, payload):
        event_type = payload.get('event_type')
        details = payload.get('details', {})

        # Post standard Pygame events directly (no wrappers) so the main loop handles them transparently
        if event_type == 'click':
            pos = details.get('pos')
            btn = details.get('button', 1)
            pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": pos, "button": btn}))
            pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, {"pos": pos, "button": btn}))
        elif event_type == 'key':
            key_code = details.get('key_code')
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, {"key": key_code}))
            pygame.event.post(pygame.event.Event(pygame.KEYUP, {"key": key_code}))
        elif event_type == 'drag_and_drop':
            start_pos, end_pos = details.get('start_pos'), details.get('end_pos')
            # Cap steps to 20 to prevent event queue flooding and main thread rendering lag
            steps = min(20, details.get('steps', 5))
            duration = details.get('duration_ms', 100)
            
            def run_drag():
                pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": start_pos, "button": 1}))
                x1, y1 = start_pos
                x2, y2 = end_pos
                for step in range(1, steps + 1):
                    t = step / steps
                    pygame.event.post(pygame.event.Event(pygame.MOUSEMOTION, {
                        "pos": [int(x1 + (x2-x1)*t), int(y1 + (y2-y1)*t)], "buttons": (1, 0, 0)
                    }))
                    time.sleep((duration / steps) / 1000.0)
                pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, {"pos": end_pos, "button": 1}))
            threading.Thread(target=run_drag, daemon=True).start()

        self.send_json_response(202, {"status": "Accepted"})

def start_api_server(host='127.0.0.1', port=8080):
    shared_state = SharedGameState()
    DiagnosticAPIServer.shared_state = shared_state
    server = http.server.HTTPServer((host, port), DiagnosticAPIServer)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, shared_state
```

---

## 4. Visual Prompt Engineering System

To support open-ended visual analysis of various physical and biological features, we implement a dynamic visual prompt generator. 

### 4.1 Optimized Visual Prompt Generator (`OptimizedVisualPromptGenerator`)
This class reads Drizzlet's `DESIGN_DOCUMENT.md`, splits it into heading-body section blocks, calculates relevancy scores based on keyword occurrences, and constructs the multimodal prompt:

```python
import os
import re
import json
from typing import Dict, Any, Tuple, List

class OptimizedVisualPromptGenerator:
    def __init__(self, design_doc_path: str):
        self.design_doc_path = design_doc_path
        self.sections: List[Tuple[str, str]] = []
        self._load_and_parse_doc()

    def _load_and_parse_doc(self):
        if not os.path.exists(self.design_doc_path):
            return
        with open(self.design_doc_path, "r", encoding="utf-8") as f:
            content = f.read()
            
        pattern = re.compile(r'^(#+ [^\n]+)', re.MULTILINE)
        parts = pattern.split(content)
        
        if parts[0].strip():
            self.sections.append(("", parts[0].strip()))
            
        for i in range(1, len(parts), 2):
            heading = parts[i]
            body = parts[i+1] if i+1 < len(parts) else ""
            self.sections.append((heading, body.strip()))

    def extract_relevant_spec(self, goal: str) -> str:
        keywords = {
            "myxophage": ["myxophage", "viscoplastic", "rolling", "cahn-hilliard"],
            "scolopendrid": ["scolopendrid", "metachronal", "gait", "ik"],
            "pterovelum": ["pterovelum", "lift", "aerodynamic", "stall", "glider"],
            "adhesipod": ["adhesipod", "wall-grip", "adhesion", "jkr", "peeling"],
            "saltator": ["saltator", "spring-leg", "muscle", "damping"],
            "bathynaut": ["bathynaut", "cephalojet", "propulsion", "cavitation"],
            "geo-borer": ["geo-borer", "boring", "peristaltic"],
            "glossa-raptor": ["glossa-raptor", "viscoelastic", "swing", "cable"],
            "wfc": ["wfc", "wave function collapse", "buckling", "column"],
            "biome": ["canopy", "shallows", "bioluminescent", "spireland", "chasm"],
            "ecosystem": ["ecosystem", "flocking", "acoustic", "sound"],
            "combat": ["diegetic", "permittivity", "hud", "bleeding"]
        }
        lowered_goal = goal.lower()
        matched_categories = [cat for cat, terms in keywords.items() if any(term in lowered_goal for term in terms)]
        
        if not matched_categories:
            return "Standard rendering: deep slate colors, Outfit font, 60fps refresh."
            
        best_section = None
        best_score = -1
        
        for heading, body in self.sections:
            heading_lower, body_lower = heading.lower(), body.lower()
            heading_matches = sum(1 for cat in matched_categories for term in keywords[cat] if term in lowered_goal and term in heading_lower)
            body_matches = sum(1 for cat in matched_categories for term in keywords[cat] if term in lowered_goal and term in body_lower)
            
            if heading_matches > 0 or body_matches > 0:
                match = re.match(r'^(#+)', heading)
                heading_level = len(match.group(1)) if match else 0
                # Heuristic: heading matches weighted higher, plus depth level boost
                score = (heading_matches * 100) + (body_matches * 10) + heading_level
                if score > best_score:
                    best_score = score
                    best_section = f"{heading}\n{body}"
                    
        return best_section if best_section else "Standard rendering: deep slate colors, Outfit font, 60fps refresh."

    def generate_prompt(self, goal: str, grid_meta: Dict[str, Any]) -> str:
        spec = self.extract_relevant_spec(goal)
        layout = f"Contact sheet grid: {grid_meta['rows']}x{grid_meta['cols']}.\n"
        for i, ts in enumerate(grid_meta.get("timestamps", [])):
            layout += f"- Frame {i}: Time {ts:.2f}s.\n"

        return f"""You are the visual verification oracle for Drizzlet.
Analyze the attached visual contact sheet representing a simulation test run.
A red outline and numbering (0-8) have been added to the corners of each frame in the contact sheet.

### 1. Test Goal
{goal}

### 2. Physical/Rendering Specs
{spec}

### 3. Contact Sheet Layout
{layout}

### 4. Output Requirement
Return a JSON object containing:
- "accept" (bool): true if visual rendering matches all specs and has no bugs.
- "reject" (bool): true if there are layout bugs, overflows, clipping, or incorrect physical transitions.
- "reason" (str): summary of verdict.
- "bugs" (array of objects): each with "id", "component", "severity" (critical/major/minor), "description", "bounding_box" [ymin, xmin, ymax, xmax] normalized 0-1000, "spec_violation", and "reproduction_suggestion".
"""

def parse_json_response(raw_response: str) -> dict:
    """Robust parser that strips markdown code fences before parsing JSON."""
    cleaned = raw_response.strip()
    if cleaned.startswith("```"):
        match = re.search(r'^```(?:json)?\s*(.*?)\s*```$', cleaned, re.DOTALL)
        if match:
            cleaned = match.group(1).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        sub_match = re.search(r'(\{.*\})', cleaned, re.DOTALL)
        if sub_match:
            return json.loads(sub_match.group(1))
        raise
```

---

## 5. End-to-End Test Loop & FSM Integration

The visual testing loop runs as a closed-loop step within the GHEI pipeline:

```mermaid
graph TD
    A["Drizzlet Simulation Run (Pygame)"] -->|"Capture Frames (t_0 to t_N)"| B["Contact Sheet Assembler"]
    B -->|"Generate Contact Sheet Image (.png)"| C["Dynamic Prompt Generator"]
    D["Test Goal / Task Specification"] --> C
    E["Drizzlet DESIGN_DOCUMENT.md Excerpts"] --> C
    C -->|"Contextual Multimodal Prompt"| F["Gemini 3.5 Flash (Vision LLM)"]
    F -->|"Structured JSON Critique"| G["JSON Critique Parser"]
    G -->|"Accept (Verdict: True)"| H["Promote Task to Green Commit"]
    G -->|"Reject (Verdict: False)"| I["FSM Backtracking / Parameter Remediation"]
    I -->|"Adjust Physics / Rendering Params"| A
```

### 5.1 FSM State Transitions & Mealy Outputs

| Current State | Event | Next State | Action / Mealy Output |
| :--- | :--- | :--- | :--- |
| **`ST_EXPERIMENT_SETUP`** | `σ_setup_ok` | **`ST_EXPERIMENT_RUN`** | Bind X11 sockets, launch Xvfb display, start FFmpeg fMP4 screencast |
| **`ST_EXPERIMENT_RUN`** | `σ_run_success` | **`ST_ANALYSIS`** | Stop FFmpeg recorder, trigger contact sheet build, read REST API states |
| **`ST_ANALYSIS`** | `σ_confirm` | **`ST_INTEGRATION`** | Run Gemini Visual Critic. Accept verdict -> advance to git integrate |
| **`ST_ANALYSIS`** | `σ_refute` | **`ST_BACKTRACK`** | Reject verdict -> extract `reproduction_suggestion`, decrement budget |
| **`ST_BACKTRACK`** | `σ_backtrack_retry` | **`ST_HYPOTHESIS`** | Apply parameter tweaks (e.g. reduce `physics_dt`) and restart loop |
| **`ST_BACKTRACK`** | `σ_spent` | **`ST_REJECTED`** | Backtrack budget spent -> write `.exhausted` and abort |

### 5.2 Atomic Disk State Serialization
To prevent state loss or lock corruption under high concurrency, all task state modifications (like backtracking counts) must utilize lock-guaranteed serialization:
1. Acquire an exclusive `flock` on the lockfile.
2. Load current task data from `tasks/<task_id>.json`.
3. Increment count variables.
4. Serialize to a temporary file in the *same directory* (to prevent partition-crossing link issues).
5. Perform an atomic rename (`os.replace`) to overwrite the original task file.

---

## 6. Walkthrough of a Full Test Loop Iteration

To verify the loop is airtight, we trace a full iteration:

### Step 1: Bootstrap & Server Start
1. The GHEI coordinator checks `/proc/<pid>/cmdline` to clean up any stale Xvfb displays, then spawns display `DISPLAY=:101`.
2. Drizzlet launches inside the Bubblewrap sandbox using:
   ```bash
   LIBGL_ALWAYS_SOFTWARE=1 DISPLAY=:101 python main.py
   ```
3. The background HTTP server starts listening at `http://127.0.0.1:8080`.
4. The test coordinator queries `http://127.0.0.1:8080/api/state` using a challenge-response HMAC handshake to confirm the app is ready.

### Step 2: Input Injection & Capture
1. GHEI starts the screencaster:
   ```bash
   ffmpeg -y -f x11grab -video_size 1280x1024 -i :101 -movflags empty_moov+default_base_moof -flush_packets 1 record.mp4
   ```
2. The coordinator sends user inputs via POST requests to `/api/input` (e.g. drag a joint from `[400, 150]` to `[400, 300]`).
3. Drizzlet processes the events, updates physics, and writes a pre-serialized state snapshot to memory.
4. After 2 seconds, the coordinator stops FFmpeg, saving `record.mp4`.

### Step 3: Feedback Ingestion & Critique
1. GHEI extracts 9 frames from the video, adds border overlays and frame indices, and stitches them into `contact_sheet.png`.
2. The `VisualPromptGenerator` constructs a prompt specifying the test goal (e.g. *"Verify the active ragdoll does not clip through the floor partition"*).
3. The coordinator calls the `gemini_api` endpoint with the image and prompt.
4. Gemini returns the JSON critique, which is parsed and sanitized by `parse_json_response`:
   ```json
   {
     "accept": false,
     "reject": true,
     "reason": "The ragdoll's tail segment clipped through the floor in Frame 5.",
     "bugs": [
       {
         "id": "BUG-001",
         "component": "Scolopendrid Locomotion",
         "severity": "critical",
         "description": "Tail segment clips through floor partition.",
         "bounding_box": [500, 300, 550, 350],
         "spec_violation": "QP-CBF Safe Boundary constraint",
         "reproduction_suggestion": "Decrease physics_dt to 0.008s to improve collision solver accuracy."
       }
     ]
   }
   ```

### Step 4: Parameter Remediation & Re-run
1. The FSM transitions to `ST_BACKTRACK`.
2. The `RemediationEngine` parses the critique. It detects `"decrease physics_dt"` in the suggestion, updates the local config file setting `physics_dt: 0.008`, and increments the `backtrack_count` in `tasks/<task_id>.json` on disk (written atomically under lock).
3. GHEI triggers `σ_backtrack_retry` and starts the loop again at **Step 1** with the new parameters.
