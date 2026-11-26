# Architecture

## Local application

`app/manage.py` controls a hidden FastAPI/Uvicorn process at 127.0.0.1:8765. BAT launchers resolve their own directory, prefer an optional project Python runtime, then the installed Python. A random per-run controller secret and instance ID live only in ignored data/server.json and child process environment. Shutdown verifies the service identity; it never kills processes by broad executable name. No Codex CLI commands are required from normal users.

React 19 + TypeScript + Vite, Lucide icons and plain responsive CSS provide the dashboard. Plain CSS was selected over Tailwind to reduce dependencies and build complexity. Local fonts avoid CDN requests. FastAPI serves only frontend/dist and registered MP4 output endpoints, never the project root or generated HTML. Hash navigation needs no history rewrite. SSE sends durable queue snapshots, not synthetic progress.

## Storage and queue

SQLite has WAL, busy timeout, foreign keys and versioned migrations. API transactions save projects, scenes, scripts, license metadata and review records. `backend/queue_manager.py` claims one eligible pending job transactionally and starts one isolated local Python worker process. FFmpeg is a further owned subprocess with fixed arguments and two CPU encoder threads. It runs trusted ASS scene captions against an original color/card template. Worker state persists before stages; progress comes from FFmpeg encoded timestamps. No script means the job honestly waits. Cancellation cleans temporary outputs; safe pause points are between stages. Recovery marks interrupted work paused for explicit resume.

Completed previews require local approval before a final job is created. Output is rendered to the system temporary disk, then copied to OUTPUTS. CREATORFORGE_DATA_DIR and CREATORFORGE_OUTPUT_DIR override storage. Neither generated code nor a composition chooses an arbitrary path or process command.

## Rendering boundaries

`FFmpegRenderer` is the functional Phase 1 production fallback. It renders animated text scene cards, not synthesized character animation or voice. `HyperFramesRenderer` is the primary adapter for trusted app-owned scene cards, selected after its successful smoke, with FFmpeg fallback. `tools/hyperframes_smoke.py` verifies the pinned CLI against a trusted original HTML/GSAP composition and installed Chrome/FFmpeg. Its result is authoritative in docs/hyperframes-smoke.json. Even a successful smoke does not mean arbitrary AI-authored HTML is approved for execution. General browser composition support needs validated network and file isolation in Phase 2.

## AI boundaries

Manual provider exports a strict JSON-schema prompt, imports scripts/scenes/characters/metadata, checks timing and stores hashes/results in SQLite. Asset import accepts small SVG/PNG/JPEG payloads, generates safe UUID paths and records the supplied license. SVG scripts, event handlers, external references, DTD and unknown tags are rejected. Imported art is stored for later composition; cards currently use text.

`CodexAppServer` uses only the official newline JSON-RPC interface, an independent CODEX_HOME and the OS keyring. It implements initialize, auth status, supported ChatGPT OAuth, login cancellation and model detection without reading hidden Desktop credentials. Runtime inference is gated pending verified tool isolation. Transient retry/backoff and cancellation helpers exist; end-to-end automatic generation/quota handling is not claimed. Prompts and validated results are cached by content/request hash. No paid API keys or unofficial endpoints.

## Setup and portability

Node 24 and Python 3.12 are reused from installed runtimes. Three tiny Python wheels are extracted locally, relying on existing Pydantic/AnyIO/H11/Click. No whole environment is copied. npm 10.9.2 is bootstrapped only for its official package resolver. A direct installer uses npm's semver resolver, checks SHA-512 package integrity and extracts selected platform dependencies without executing hooks. A local npm proxy was attempted but loopback setup connections timed out; the direct path retains exact transfer accounting. DEPENDENCIES.lock.json records the resolved package graph. No npm full-history clone, browser, model or Docker download.

Future portable distribution must include a licensed standalone Python runtime plus all exact Python dependencies. This Phase 1 checkout is relocatable on the current PC, not yet a fully self-contained application for arbitrary PCs. Authentication is outside portable data. Account tokens must never enter a USB distribution or GitHub checkpoint.
