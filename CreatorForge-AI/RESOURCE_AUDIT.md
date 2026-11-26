# Read-only resource audit — 2026-11-25

Source: the user-specified GTA 6 - YT project. Only directory metadata, public source code and public licenses inspected. No credential files or private media opened. Original project never written to or executed.

- FFmpeg and FFprobe: present (~105 MB each); copied only these binaries into new tools/ (excluded from Git). CPU rendering supported. See build configuration in docs/ffmpeg-build.txt.
- Whisper: faster-whisper 1.2.1, CTranslate2 4.6.0, downloaded tiny/base models found; inventoried, not copied or loaded. Reuse by explicit configured path in later phase.
- Captions: Python caption studio and upstream captions, pysubs2, ASS/FFmpeg rendering. Audited for capabilities; independent new renderer avoids copying project-specific code.
- Audio: av, numpy and FFmpeg available; no licensed public music/SFX asset pack identified. No private media reused.
- TTS: no standalone reusable voice model found; narration remains a future adapter. No voice download.
- Fonts: Inter and Noto/Devanagari present. Selected public fonts copied with available licenses. Verify distribution notices before portable packaging.
- Python: GTA embedded 3.12 runtime and installed packages available; no virtual environment copied. Existing Anaconda 3.12 used for development.
- Node: existing Codex runtime Node 24.22.3; no npm executable on PATH or standard npm cache found. Bootstrap minimal npm through budget manager.
- Chrome and Edge installed; reuse existing browser, block Puppeteer automatic browser downloads.
- Frontend: GTA studio is plain HTML/CSS/JS, not a React component library; no components copied.
- YouTube: app/youtube.py implements OAuth; source inspected for capability only. No tokens, client secrets, configuration or channel data reused. OAuth/publishing deferred.
- Portability: BAT launchers and embedded runtime provide useful patterns. New launchers and portable paths implemented independently.

DEPENDENCY_INVENTORY.json records directory sizes, installed distribution names and reviewed source hashes. Configurable external resources remain machine-local. Source media directories and configuration contents intentionally excluded.
