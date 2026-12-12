# Contributing to astrbot-wechat-kit

Contributions are welcome — especially new poster templates, upstream-friendly TTS/STT adapter improvements, Linux/VPS deployment notes, and troubleshooting fixes.

## Development Workflow

1. Fork this repository and create a feature branch (`git checkout -b feat/your-change`).
2. Keep all config templates strictly sanitized — never commit real API keys, WeChat account IDs, tokens, or personal group IDs.
3. Verify Python syntax and JSON validity before opening a PR:
   ```bash
   python3 -m py_compile scripts/family_morning_brief.py patches/apply_volcengine_v3_patch.py patches/volcengine_tts_v3.py
   python3 -c 'import json, glob; [json.load(open(p, encoding="utf-8")) for p in glob.glob("config/*.json")]'
   ```
4. Open a pull request describing what changed and how you tested it.
