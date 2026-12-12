# astrbot-wechat-kit

> 基于 [AstrBot](https://github.com/AstrBotDevs/AstrBot) 与 [WeChat Native](https://github.com/neozhu/astrbot-plugin-wechat-native) 的个人/家庭微信 AI 管家实战套件：免 Docker 在 macOS 跑通群聊 `@` 回复、微信原生语音条（豆包 V3 适配补丁）、看图识字、联网搜索与每日双城早安长图。

![每日家庭早安长图示例（北京 × 上海）](assets/morning-brief-demo.png)

> 上图仅为本套件内置的「每日早安长图」扩展功能示例（以北京 × 上海为例）；完整能力同时包含 **微信文字聊天、发原生语音条、听懂微信语音、看图识字、实时联网与群聊总结**。

## 这个仓库解决了什么问题？

很多人想给家人群或熟人小群配一个“有人味儿”的微信 AI 助手，按网上教程拼装时常卡在几个具体问题上：

1. **火山引擎新账号 TTS 403 报错**：AstrBot 内置的 `volcengine_tts` 仍使用旧版 `/api/v1/tts`，而火山引擎新开通的豆包语音合成 2.0 仅支持 V3 接口（`/api/v3/tts/unidirectional` + `seed-tts-2.0`）。本仓库提供现成兼容补丁 [patches/volcengine_tts_v3.py](patches/volcengine_tts_v3.py) 及一键应用脚本。
2. **默认回复“AI 味太重”、语音刷屏**：默认人设容易长篇大论加 Markdown 排版，且开启 TTS 双输出时每句话既发字又念一遍。本仓库提供实测调优的**熟人口语短句人设模板**与 **25% 概率纯语音** 配置参考。
3. **缺“看图识字”与“早安长图”**：纯文本模型（如 `deepseek-chat`）无法直接看图。本仓库采用 **DeepSeek（聊天 + 听语音 STT）+ 豆包视觉（图片转述 OCR）+ 豆包 V3（发语音）+ AnySearch（免 Key 联网）** 的低成本混搭方案，并附带可配置的多城早安长图生成与微信发送脚本 [scripts/family_morning_brief.py](scripts/family_morning_brief.py)。
4. **手机切号导致微信机器人被踢下线**：整理了 macOS 免 Docker 运行 `agent-wechat` 与安卓手机「应用分身」常驻挂小号的实操避坑记录。

> **定位说明**：本仓库是面向个人与家庭小群的**配置模板、适配补丁与早报工具套件**，核心机器人运行框架和微信协议能力来自上游优秀开源项目（见文末致谢）。

---

## 核心能力与架构

```text
微信群 / 私聊（闲置小号，建议安卓应用分身常驻）
        │
        ▼
agent-wechat-native (`wx serve`, 127.0.0.1:6174)
        │  SSE 事件流 + /v1 API
        ▼
AstrBot (v4.30+, 127.0.0.1:6185) + astrbot-plugin-wechat-native
   ├── 对话大脑：DeepSeek (`deepseek-chat`)
   ├── 听语音 STT：DeepSeek STT（复用同一个 DeepSeek Key）
   ├── 发语音 TTS：火山引擎豆包语音合成 2.0（通过 V3 补丁，默认 25% 概率纯语音）
   ├── 看图识字：火山方舟豆包视觉（`doubao-seed-2-1-lite`，AstrBot 图片转述）
   └── 实时联网：AstrBot 内置 AnySearch（免 Key 查天气/新闻）

独立定时脚本：scripts/family_morning_brief.py
   └── Open-Meteo 实时多城天气 + Bing 中文民生 RSS + DeepSeek 文案 + Chrome Headless 截长图 ──▶ `wx` 自动发群
```

### 已验证能力（macOS Apple Silicon + AstrBot v4.30.4 + wx v4.6.2）
- 私聊与微信群真实 `@` 回复、群聊摘要（`@机器人 总结群聊`）、红包暖场
- 平时纯文字短句、按概率发微信原生 `.silk` 语音气泡（不重复文字刷屏）
- 接收普通话微信语音并转文字理解
- 接收图片（药盒、截图、菜品、文章图等）自动 OCR/识图后用口语解释
- 免 Key 联网查实时天气与最新新闻
- 多城家庭每日早安长图渲染（Retina 2x PNG + 自动裁切）与暖场提问文案生成

---

## 环境要求

- **操作系统**：已完整验证于 **macOS（Apple Silicon）**；Linux 理论上可参考调整 Chrome 路径后运行（未实测）。
- **基础工具**：`uv`、`node` / `npm`、`git`、`ffmpeg`、Google Chrome（用于早安长图无头渲染）。
- **微信账号**：强烈建议使用**闲置微信小号**，且需保持一台手机（或安卓「应用分身」）常驻登录该小号；**切勿使用主力微信号**。
- **API 凭证**（均按量付费/带免费额度，成本极低）：
  - DeepSeek API Key（同时用于聊天与 STT）
  - 火山引擎「豆包语音」应用 APP ID & Access Token（新号含免费试用字符额度）
  - 火山方舟 API Key（开通视觉模型如 `doubao-seed-2-1-lite-260915`，新号含 50 万免费 tokens）

---

## 快速开始

### 1. 安装并初始化 AstrBot（免 Docker）

```bash
uv tool install astrbot --python 3.12
mkdir -p ~/astrbot-workspace && cd ~/astrbot-workspace
astrbot init
```

### 2. 安装 WeChat Native 服务端与 AstrBot 插件

```bash
# 安装 agent-wechat CLI
npm install -g @agent-wechat/cli

# 克隆微信适配器插件到 AstrBot 插件目录
cd ~/astrbot-workspace/data/plugins
git clone --depth 1 https://github.com/neozhu/astrbot-plugin-wechat-native.git
```

准备 `wechat-native` 目录与密钥（参考 [config/server.example.toml](config/server.example.toml)）：

```bash
mkdir -p ~/astrbot-workspace/wechat-native/data
chmod 700 ~/astrbot-workspace/wechat-native ~/astrbot-workspace/wechat-native/data
umask 077 && openssl rand -hex 32 > ~/astrbot-workspace/wechat-native/api-token
```

启动本地微信守护进程并扫码登录小号：

```bash
wx serve --server-config ~/astrbot-workspace/wechat-native/server.toml
# 另开终端：
wx accounts create --alias family-bot --server http://127.0.0.1:6174 --token-file ~/astrbot-workspace/wechat-native/api-token
wx auth login --account family-bot --strategy qr --qr-output ./login-qr.png --server http://127.0.0.1:6174 --token-file ~/astrbot-workspace/wechat-native/api-token
```

### 3. 打上火山引擎豆包语音 V3 补丁

```bash
python3 patches/apply_volcengine_v3_patch.py
```

该脚本会自动备份原 `volcengine_tts.py` 为 `.py.bak`，并写入同时兼容 V1 与 V3（`seed-tts-2.0`）的适配器。

### 4. 配置模型、人设与微信适配器

1. 参考 [config/cmd_config.example.json](config/cmd_config.example.json)，将你的真实 API Key、`account_id`、`token_file` 填入 AstrBot 后台（`http://localhost:6185`）或 `data/cmd_config.json`。
2. 参考 [config/persona_family.example.txt](config/persona_family.example.txt)，在 AstrBot WebUI 的 **人格设定** 中替换默认人设。
3. 启动 AstrBot：

```bash
cd ~/astrbot-workspace
astrbot run --port 6185
```

### 5. 生成并预览「每日家庭早安长图」

1. 复制 [config/morning_brief.example.json](config/morning_brief.example.json) 为 `morning_brief.json`，修改里面的城市坐标和机器人昵称。
2. 运行预览（仅生成图片，不发送微信）：

```bash
export DEEPSEEK_API_KEY="YOUR_DEEPSEEK_API_KEY"
python3 scripts/family_morning_brief.py --config morning_brief.json --out-dir ./output --open
```

3. 确认效果满意后，可通过 `--send-to <群ID@chatroom>` 发送到指定微信群，并配合 macOS `launchd` 或 `cron` 每天定时触发。

---

## 常见踩坑与排查

- **扫码几分钟后被踢下线（`logged_out`, `serviceCode: -13 / -100`）**：微信电脑/协议端依附手机登录态。如果你扫完码把手机切回主号，机器人会自动联动退出。**解决**：用闲置旧手机或安卓手机自带的「应用分身」单独挂着小号不退出。
- **WebChat 测试时没触发豆包语音**：AstrBot 的 TTS 仅在非流式回复时触发。在 WebChat 右上角「设置 → 聊天」关闭「流式输出」即可测出语音（微信端本身是非流式，不受此影响）。
- **火山引擎 TTS 报 `3001 requested resource not granted`**：新创建的语音合成应用走的是 V3 接口，确认已运行 `patches/apply_volcengine_v3_patch.py` 且 `api_base` 为 `https://openspeech.bytedance.com/api/v3/tts/unidirectional`、`volcengine_cluster` 为 `seed-tts-2.0`。
- **风控与合规提示**：任何非官方个人微信接入方式均存在一定风控概率。请仅在个人/家庭小群低频使用，开启 `group_reply_mode: "mention"` 防止刷屏，切勿用于群发营销。

---

## 项目结构

```text
astrbot-wechat-kit/
├── assets/
│   └── morning-brief-demo.png       # 真实生成的双城家庭早安长图样例
├── config/
│   ├── cmd_config.example.json         # 脱敏 AstrBot 多模型与微信适配器配置模板
│   ├── morning_brief.example.json      # 早安长图城市与发送配置模板
│   ├── persona_family.example.txt      # 家人群去 AI 味口语人设模板
│   └── server.example.toml             # agent-wechat-native 服务端配置模板
├── patches/
│   ├── volcengine_tts_v3.py            # AstrBot 火山引擎 TTS V3 兼容适配器
│   └── apply_volcengine_v3_patch.py    # 补丁安装与备份脚本
├── scripts/
│   └── family_morning_brief.py         # 多城天气 + 简讯 + Chrome 无头长图生成与发送脚本
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
├── ROADMAP.md
└── SECURITY.md
```

---

## 路线图与贡献

- 计划中的改进见 [ROADMAP.md](ROADMAP.md)
- 欢迎提 Issue 或 PR，见 [CONTRIBUTING.md](CONTRIBUTING.md)
- 安全与密钥规范见 [SECURITY.md](SECURITY.md)

## 上游致谢

本套件站在以下优秀开源项目之上：
- [AstrBotDevs/AstrBot](https://github.com/AstrBotDevs/AstrBot)
- [neozhu/astrbot-plugin-wechat-native](https://github.com/neozhu/astrbot-plugin-wechat-native)
- [thisnick/agent-wechat](https://github.com/thisnick/agent-wechat)

## 许可证

本项目基于 [MIT License](LICENSE) 开源。
