# Skills and reference evaluation — 2026-11-25

Availability was checked against the exact public GitHub URLs. A 404 means unavailable at that spelling at audit time, not a conclusion about private/deleted repositories. No repository history was cloned and no third-party install script executed.

| Requested repository | Availability / license evidence | Phase 1 decision |
| --- | --- | --- |
| [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | Available; Apache-2.0; Node >=22, FFmpeg, browser | Pinned npm 0.9.94. Reviewed core skill and deterministic format/motion/runtime references saved in skills/hyperframes. Plugin installer/telemetry not executed. See smoke report for operational status. |
| [yt-dlp/yt-dlp](https://github.com/yt-dlp/yt-dlp) | Available; Unlicense source, binary notices vary | GTA installation inventoried; no download interface enabled. Use only for owned/authorized media in a later phase. |
| [openai/whisper](https://github.com/openai/whisper) | Available; MIT code/weights | Existing faster-whisper and tiny/base resources identified; no PyTorch install or weights downloaded/copied. |
| [kajisho5/ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill) | Available; MIT; Python 3.10+, FFmpeg 6.1+ | SKILL.md reviewed remotely; requires a substantial scripts/reference closure. Skipped installation: independent small renderer already covers Phase 1; no unreviewed scripts run. |
| [ychol-kr/claude-ffmpeg-skill](https://github.com/ychol-kr/claude-ffmpeg-skill) | Exact URL returned 404; license unverified | Unavailable, not installed. |
| [kurbaltaev/ghost-editor](https://github.com/kurbaltaev/ghost-editor) | Exact URL returned 404; license unverified | Unavailable, not installed. |
| [agricidaniel/claude-shorts](https://github.com/agricidaniel/claude-shorts) | Available as AgriciDaniel/claude-shorts; MIT | Remotion-based captions and long-to-short workflow; deferred to avoid a second renderer and unnecessary dependencies. |
| [cloudai-x/threejs-skills](https://github.com/cloudai-x/threejs-skills) | Available; MIT; current docs target r186 | Reviewed documentation-only threejs-fundamentals skill + license saved. No Three.js runtime or models installed. |
| [impertio-studio/threejs-claude-skill-package](https://github.com/impertio-studio/threejs-claude-skill-package) | Exact URL returned 404; license unverified | Unavailable, not installed. |
| [iart-ai/motion-skills](https://github.com/iart-ai/motion-skills) | Available; MIT | Large multi-pack reference library; deferred. Existing deterministic original cards meet Phase 1 needs. |
| [Barty-Bart/motion-graphics](https://github.com/Barty-Bart/motion-graphics) | Available; README MIT; fonts OFL, icons ISC, listed SFX CC0 | Potential later source for reviewed small SFX/motion skills; no sound assets or scripts downloaded now. |
| [mattypark/Motion-graphics-skill](https://github.com/mattypark/Motion-graphics-skill) | Available; LICENSE at default main URL returned 404; license not verified | Not installed or copied. License verification required before reuse. |
| [LPengYang/MotionClone](https://github.com/LPengYang/MotionClone) | Available; no LICENSE at checked main path | Model-heavy video diffusion implementation; excluded for resource/compute budget and unverified reuse terms. |
| [Bujiazi/MotionClone](https://github.com/Bujiazi/MotionClone) | Redirects to LPengYang/MotionClone | Same upstream, not a separate resource; excluded. |
| [zhuyansen/awesome-claude-video-skills](https://github.com/zhuyansen/awesome-claude-video-skills) | Available; list CC0 1.0, entries have individual licenses | Discovery reference only; no bulk install and no inherited trust in listed repositories. |

Official HyperFrames README documents `npx skills add heygen-com/hyperframes` (pick Core Skills) and `npx hyperframes skills update`. Both may fetch extra components; neither was run blindly. Minimal text was fetched with tools/install_reviewed_skills.py, size checks and the persistent ledger. Source URLs and SHA-256 hashes are in skills/manifest.json. These are reference-only, not fully activated Codex skill installations; unsupported wrapper dependencies are not hidden.

External instructions requesting telemetry beacons, unbounded installs or security changes do not override the user's constraints. No account telemetry, secret access or publishing was authorized by these references.
