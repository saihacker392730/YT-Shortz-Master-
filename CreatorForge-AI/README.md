# CreatorForge AI

A local Windows studio for original Shorts and long-form video projects. Phase 1 provides project creation, durable production jobs, Codex Desktop prompt/JSON exchange, reviewed local previews and CPU MP4 exports. See DEVELOPMENT_STATUS.md for tested capabilities and explicit limits.

## Launch on this computer

Double-click **START_CREATORFORGE.bat**. It opens **http://127.0.0.1:8765** in your browser and starts a hidden local service. Double-click **STOP_CREATORFORGE.bat** to stop safely. No Codex CLI command is needed for normal use. Do not open frontend/index.html directly.

The launchers resolve their own location, so the workspace can change drive letters. This checkout uses the existing Python 3.12 installation plus small libraries in runtime/python-libs. It is not yet a complete standalone USB distribution for another PC. Node is needed only for rebuilding and HyperFrames. Account sign-in material is never packaged.

## Make your first video

1. Open **Create Content**, choose a category/language/format and duration, enter a topic, then save the project.
2. In **Video workspace**, click **Export Codex prompt**. Submit that text in Codex Desktop using your existing subscription.
3. Paste/import the returned JSON. Scene durations must total the saved duration. Use **Load workflow example** to test without making an AI request; it is a clearly labelled handcrafted example.
4. Click **Validate & render preview**. The production queue runs one CPU renderer at a time; preview uses 720p animated scene captions.
5. Watch the preview, click **Approve preview**, then **Render final**. Export the final MP4 at the selected resolution, 1080p by default.

Phase 1 production selects HyperFrames for a safe app-owned card template, with a CPU FFmpeg fallback. Voice, music, advanced animation directions and thumbnail concepts are saved as creative preferences, not automatically synthesized. Channels, trends, uploads, analytics and full timeline editing are future phases. HyperFrames has a separate installation/smoke report; no arbitrary generated HTML executes in the application.

## Downloads and setup

The user's amended **1 GB (decimal)** allowance applies across all three phases. DOWNLOAD_BUDGET.json is persistent and authoritative. Phase ceilings are 600 MB / 900 MB / 1 GB cumulative. All dependency response bodies pass through tools/budget.py, which checks local cache, rejects unknown transfer sizes, reserves known bytes before reading and records actual bytes. HTTP/TLS headers, documentation fetched by remote browsing tools and runtime Codex conversations are outside its body-byte counter and explicitly described in the ledger. No model/browser/Docker downloads or post-install hooks.

Existing FFmpeg/FFprobe and licensed fonts were copied selectively from the read-only GTA project. No account credentials, media or virtual environment was copied. RESOURCE_AUDIT.md and DEPENDENCY_INVENTORY.json contain the audit.

Developer setup/rebuild commands, run from this folder in PowerShell:

```powershell
# Initial setup on a suitable existing Python/Node installation only:
python tools/setup_phase1.py --audit
python tools/setup_phase1.py --bootstrap
node tools/install_node.mjs
python tools/license_report.py
# Build/check without any network transfers:
node node_modules/typescript/bin/tsc --noEmit -p frontend/tsconfig.json
node node_modules/vite/bin/vite.js build --config frontend/vite.config.ts
python -u tests/test_phase1.py
```

Do not blindly rerun package setup when the dependencies are already present. The installer is budgeted and caches transferred archives, but extraction still costs disk activity. Exact resolved versions/integrities are in DEPENDENCIES.lock.json. Use tools/restore_node.py to restore those exact packages. Python prerequisites and compatible existing libraries are listed in requirements.txt. A future clean-PC bootstrap must budget missing Python dependencies explicitly; it must not run an uncapped pip install.

## Privacy and storage

The service binds only to loopback, accepts same-origin JSON mutations and validates paths/content. Generated scripts are data, not executed code. SVG active content is rejected and assets get UUID paths. The server serves the built UI and registered MP4 outputs only. Channel credentials are not stored in the general project database.

SQLite and controller metadata: data/. Local projects/assets: projects/. MP4s: outputs/. Logs: logs/. Optional storage overrides: CREATORFORGE_DATA_DIR and CREATORFORGE_OUTPUT_DIR. Build artifacts, source and documentation can be backed up separately from these ignored private folders. Stop the application before making a database backup; preserve SQLite/WAL together if backing up while live.

## Codex integration

Manual mode works now and is always labelled honestly. The official app-server adapter implements authentication status, supported ChatGPT sign-in/cancel and model detection using an independent Codex home and OS keyring. Automated runtime inference remains gated pending verified Windows tool isolation; subscription auth alone does not establish that isolation. No hidden Desktop credential access or unofficial endpoints.

Official references reviewed: [Codex app-server](https://developers.openai.com/codex/app-server), [Codex SDK](https://developers.openai.com/codex/sdk), [HyperFrames repository](https://github.com/heygen-com/hyperframes), [HyperFrames skill](https://github.com/heygen-com/hyperframes/tree/main/skills/hyperframes). SKILLS_INVENTORY.md records all requested repository evaluations.

## Troubleshooting

- Startup fails: inspect logs/server.log. The launcher never kills an unrelated process occupying port 8765.
- Missing Python dependency: use the audited Python environment; do not copy its entire environment or run an unbudgeted install. Tests use the same vendored library path as the launcher.
- Job waiting: import a valid script or resume a paused job. Unsupported stages do not fabricate progress.
- Render failed: open job logs and inspect the job error and logs/worker-<job-id>.log. Retry is available. Missing/deleted output files show an explicit error.
- HyperFrames blocked: read docs/hyperframes-smoke.json and logs/hyperframes-smoke.log. Do not install a browser, turn off security controls or download models as a blind fix. FFmpeg remains the working production fallback.
- Another computer: install/reuse a compatible licensed Python runtime and validate all dependency notices and storage paths before treating the folder as standalone.
