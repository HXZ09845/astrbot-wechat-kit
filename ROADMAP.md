# Roadmap

## Near-Term
- [x] Add macOS `launchd` plist templates for `wx serve` and `astrbot` daemon auto-restart on boot.
- [ ] Add macOS `launchd` plist template for automatic morning brief scheduling.
- [ ] Add lunar calendar (农历) and solar term (节气) calculation directly into `family_morning_brief.py`.
- [ ] Add optional evening family chat digest script (only sends when daily group messages exceed a configurable threshold).
- [ ] Support custom HTML poster themes (warm cream, dark editorial, elder extra-large font mode).

## Later
- [ ] Submit Volcengine TTS V3 (`seed-tts-2.0`) support upstream to AstrBot so manual patching is no longer needed.
- [ ] Add Linux headless Chromium / Playwright auto-detection for VPS deployments.
- [ ] Provide a simple CLI wizard to interactively generate `morning_brief.json` and AstrBot config snippets.
