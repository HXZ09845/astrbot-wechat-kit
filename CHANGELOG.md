# Changelog

All notable changes to this project will be documented in this file.

## [0.1.0] - 2026-12-12

### Added
- Initial public release of `astrbot-wechat-kit`.
- Volcengine Doubao TTS V3 (`seed-tts-2.0` unidirectional endpoint) compatibility patch (`patches/volcengine_tts_v3.py`) and safe installer script (`patches/apply_volcengine_v3_patch.py`).
- Configurable multi-city family morning brief poster generator & WeChat sender (`scripts/family_morning_brief.py`) with real preview (`assets/morning-brief-demo.png`).
- Sanitized AstrBot multi-model configuration template (`config/cmd_config.example.json`), `agent-wechat` server template (`config/server.example.toml`), and relaxed human-like family group persona template (`config/persona_family.example.txt`).
- Complete macOS Docker-free setup guide, troubleshooting notes, and GitHub CI syntax check.
