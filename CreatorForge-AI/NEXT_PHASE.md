# Phase 2 handoff

Read AGENTS.md, DEVELOPMENT_STATUS.md, ARCHITECTURE.md and the latest docs/PHASE1_TEST_REPORT.json first. The cumulative download limit is **1 GB**, amended from the original 500 MB. Read DOWNLOAD_BUDGET.json before any transfer; preserve at least Phase 3's 100 MB allocation unless the user explicitly changes it. Existing GTA project stays read-only. Never copy its credentials/media or entire environment.

## Verify the foundation before adding features

1. Launch with START_CREATORFORGE.bat and inspect health, dashboard, saved projects, review/export flow and diagnostics. Stop with STOP_CREATORFORGE.bat. Do not delete user data.
2. Run the TypeScript check, Vite build and `python -u tests/test_phase1.py`. Read actual smoke results in docs/hyperframes-smoke.json. Do not reinterpret a failed smoke or reference installation as an operational renderer.
3. Inspect GitHub main/checkpoint ref and the local source before pushing. Repository is `saihacker392730/YT-Shortz-Master-` (trailing hyphen). Source, docs and license notices only; no tokens, private media, DB, outputs, dependencies or runtime binaries. Changes are authorized by the user's checkpoint request, but preserve unrelated updates.

## Priority implementation

### Renderer and safe composition boundary

Resolve the specific HyperFrames smoke blocker if one is recorded. Reuse existing Chrome/Edge; do not blindly run browser ensure or download pinned Chromium. Enforce Chrome's sandbox, disable telemetry, prevent unbudgeted asset/font/network transfers, and use a per-render temporary asset root. Determine a tested API for deterministic seeking. Promote only trusted app-owned templates first. Arbitrary generated HTML/JS must not inherit account credentials, access unrelated local files or call privileged/publishing APIs. Windows OS/browser isolation must be validated before accepting code, not merely described.

Extend the renderer interface to route eligible trusted templates to HyperFrames and keep CPU FFmpeg fallback. Add scene transitions, caption template selection, SVG/canvas and audio tracks incrementally. Make capability-dependent options behave as labelled; currently voice/music/3D directions are saved plans. Reuse existing Whisper tiny/base models by configured path only if needed; no new model downloads.

### Official Codex runtime provider

The adapter currently supports the official app-server control surface but does not run inference. Verify installed protocol/schema against current official docs. Establish a tool-free or demonstrably sandboxed generation session restricted to project assets; fail closed if this is unavailable. Only managed ChatGPT OAuth and OS credential storage are allowed, no hidden Desktop tokens/API keys. Add a small opt-in structured-output generation request, real model discovery, cancellable turns, rate-limit/usage handling, tested transient-only exponential backoff and cache retrieval. Keep manual prompt/JSON/assets exchange fully usable and honestly labelled. Do not consume reset credits, email workspace owners or bypass limits.

### YouTube connection and review/publishing

Implement the official OAuth flow using a separately authorized Google client configuration. Do not silently copy GTA OAuth material. Store refresh tokens only in supported OS secure storage; project SQLite gets safe references/metadata. Connection status and analytics must be real. Uploads require a validated completed render, metadata and explicit local review. Do not publish a test video or message anyone without the user's specific instruction. Keep external uploads separate from setup bandwidth accounting.

### Editing and media

Add a practical scene editor, asset placement and narration import using approved local directories and license records. Keep the current UUID/path/SVG validation boundaries. Extend multilingual captions with the reused Noto Devanagari fonts. Add source-cited trend research only after selecting an authorized network source; it should inspire original scripts rather than copy other videos. yt-dlp is only for owned or authorized media.

## Carry forward known limits

- Current production output is silent FFmpeg animated text cards, not character animation, TTS, music generation or a full timeline editor.
- All requested database entity tables exist; channel/upload/analytics/trend/voiceover rows are foundation schema, not completed integrations.
- Basic process/queue controls are tested; resource management is conservative one-worker/two-encoder-thread configuration, not adaptive GPU/RAM scheduling.
- Portable paths work on the current PC; a clean-PC standalone Python distribution with exact dependencies/licenses still needs a budgeted packaging plan. Authentication does not travel on USB.
- Download accounting covers response bodies and rejects unknown sizes. Document transport overhead, remote research lookups and runtime traffic separately; do not claim whole-machine packet accounting.
- Reviewed skills are text references in skills/, not a full autonomous skill installation. Treat upstream updates as new untrusted material.

Update status, test report, dependency/skill/license inventories and budget after Phase 2. Leave Phase 3 focused on packaging, hardening and final acceptance; do not download large models, duplicate runtimes or Docker images.
