# astrbot-wechat-kit

> 我基于 [AstrBot](https://github.com/AstrBotDevs/AstrBot) 与 [WeChat Native](https://github.com/neozhu/astrbot-plugin-wechat-native) 搭建个人/家庭微信 AI 管家的**实战配置、豆包 V3 语音补丁与每日早安长图工具包**（macOS 免 Docker 实测通过）。

![每日家庭早安长图示例（北京 × 上海）](assets/morning-brief-demo.png)

## 这份仓库里什么是原创/增量内容？

底层机器人框架和微信协议全部来自上游开源项目（[AstrBot](https://github.com/AstrBotDevs/AstrBot)、[astrbot-plugin-wechat-native](https://github.com/neozhu/astrbot-plugin-wechat-native)、[agent-wechat](https://github.com/thisnick/agent-wechat)）。本仓库只聚焦我在实际落地过程中自己补齐的 **3 块增量产出**：

1. **火山引擎豆包 TTS V3（`seed-tts-2.0`）兼容补丁**：AstrBot 内置的 `volcengine_tts` 仍指向旧版 `/api/v1/tts`，火山引擎新开通的豆包语音合成 2.0 应用会直接报 `3001 requested resource not granted`。本仓库提供兼容 V1/V3 的补丁 [patches/volcengine_tts_v3.py](patches/volcengine_tts_v3.py) 及自动备份安装脚本。
2. **独立「多城每日早安长图」生成与推送脚本**：AstrBot 本体不包含早报长图功能。[scripts/family_morning_brief.py](scripts/family_morning_brief.py) 独立实现 Open-Meteo 多城实时天气 + Bing 中文民生 RSS + DeepSeek 文案 + Chrome Headless 自动裁切 Retina 2x 长图 + `wx` 自动发群与暖场提问。
3. **跑通的低成本混搭配置与踩坑实录**：DeepSeek（聊天 + 听语音 STT）+ 豆包 V3（25% 概率纯语音不刷屏）+ 豆包视觉（图片转述 OCR）+ AnySearch（免 Key 联网）完整脱敏模板、去 AI 味口语人设，以及 macOS 免 Docker + 安卓「应用分身」常驻挂小号的避坑方案。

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

### 6. macOS 系统级常驻保活（`launchd`，推荐）

如果只在终端窗口手动运行 `wx serve` 和 `astrbot run`，一旦窗口关闭、工具重启或电脑重启，机器人就会离线。推荐使用 [launchd/](launchd/) 目录下的两份 `LaunchAgents` 模板实现开机自启与断线自动拉起：

1. 将 `launchd/com.example.wechat-native.plist` 与 `launchd/com.example.astrbot.plist` 复制到 `~/Library/LaunchAgents/`，把里面的 `YOUR_USER`、`/path/to/wx`、`/path/to/astrbot-workspace` 替换为你的真实路径（注意保留 `EnvironmentVariables.PATH`，避免 `launchd` 找不到 `node`）。
2. 加载并启动服务：

```bash
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.example.wechat-native.plist
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.example.astrbot.plist
```

---

## 常见踩坑与排查

- **机器人突然不回话了，怎么快速定位？**：先检查两个端口 `lsof -nP -iTCP:6174`（微信端）和 `lsof -nP -iTCP:6185`（AstrBot）。最常见原因是 `6174` 的 `wx serve` 进程退出了；改用上面的 `launchd` 常驻后可根治（且重启后会自动免扫码重连）。
- **`launchd` 启动 `wx` 报错 `env: node: No such file or directory`**：`launchd` 默认不读取 shell 的 `~/.zshrc`，必须在 plist 的 `EnvironmentVariables.PATH` 中显式包含 `node` 所在目录（例如 `/opt/homebrew/bin` 或你的 nvm/node 路径）。
- **喊“语音回答”时机器人却回“我发不出语音条啦”**：大模型本身不知道下游挂了 TTS，必须在人设里明确写清“你已具备发微信语音条能力，禁止说自己发不出语音”（已同步到 [config/persona_family.example.txt](config/persona_family.example.txt)）。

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
├── launchd/
│   ├── com.example.astrbot.plist       # macOS AstrBot 开机自启/常驻模板
│   └── com.example.wechat-native.plist # macOS wx 微信端开机自启/常驻模板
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
