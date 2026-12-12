# Security Policy

## Secret Hygiene

This kit integrates with third-party model APIs and personal WeChat daemons. Never commit:
- DeepSeek, Volcengine Speech, or Volcengine Ark API keys / access tokens
- `agent-wechat` `api-token` files, login receipts, or encrypted profile databases
- Real WeChat `wxid_*` / `@chatroom` identifiers or personal chat histories

Always store local tokens with restricted permissions (`chmod 600`) and keep personal config files listed in `.gitignore`.

## Reporting a Vulnerability

If you discover a security issue or accidental credential exposure in this repository, please open a private security advisory on GitHub or contact the maintainer directly rather than posting exploit details in a public issue.
