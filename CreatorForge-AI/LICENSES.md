# Third-party licenses and distribution boundaries

The original CreatorForge application source is new work for this project. No license is inferred for the user's private project beyond the user's authorization to develop it. Third-party licenses retain their own terms.

| Resource | License / notice | Reuse |
| --- | --- | --- |
| HyperFrames 0.9.94 and skill text | Apache-2.0; skills/hyperframes/LICENSE | Local pinned package and reviewed reference text. No HeyGen cloud API account or paid feature required for the intended local smoke. |
| React / React DOM / scheduler | MIT, installed package LICENSE files | Dashboard; bundled production JS. |
| Vite / Rollup / esbuild | MIT, package notices | Build tools, local only. |
| TypeScript | Apache-2.0, installed LICENSE.txt | Development typecheck. |
| Lucide React | ISC, installed LICENSE | Dashboard icons. |
| GSAP | GSAP standard license in installed package; https://gsap.com/standard-license/ | Local original timeline smoke. Preserve license notice; do not imply MIT. |
| FastAPI | MIT, wheel distribution license | Local REST service. |
| Starlette / Uvicorn | BSD-3-Clause, wheel distribution licenses | Local web service. |
| Pydantic / AnyIO / H11 / Click / typing_extensions | Existing installed packages; respective MIT/BSD/PSF notices | Reused from installed Python. Full standalone redistribution requires carrying their exact notices. |
| npm bootstrap | Artistic-2.0 and dependency notices within runtime/npm | Resolver only; excluded from source checkpoint. |
| FFmpeg / FFprobe reused from GTA | The selected gyan.dev 9.0.2 essentials build enables GPL and version3 | Separate executable, never embedded into the app process. GPL texts and build configuration copied to docs/resource-licenses. Binaries excluded from Git. A public portable binary release needs the matching source offer/source and full build notices. |
| Inter / Noto Sans / Noto Sans Devanagari | SIL Open Font License 1.1 | Selected font files copied from public GTA resources. Original OFL notices retained in docs/resource-licenses. |
| CloudAI-X Three.js skill | MIT; skills/threejs-fundamentals/LICENSE | Text reference only. No Three.js runtime/assets downloaded. |

No private GTA media, music, SFX, OAuth material or project-specific frontend/source code is redistributed. No default music/SFX license is assumed. Imported user assets carry a license/permission record in SQLite. Do not represent imported assets as cleared beyond that user-supplied record.

DEPENDENCIES.lock.json records exact installed Node package versions, source URLs and integrity. Installed package metadata is the authoritative per-package license evidence; tools/license_report.py writes the aggregate license inventory after setup. Third-party caches/runtimes and FFmpeg executables are excluded from GitHub.
