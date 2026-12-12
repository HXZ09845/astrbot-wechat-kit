#!/usr/bin/env python3
"""
Configurable Family Morning Brief Poster Generator & WeChat Sender.

Features:
1. Fetches real-time multi-city weather via Open-Meteo (free, no API key required).
2. Fetches daily Chinese life/news headlines via Bing News RSS.
3. Uses DeepSeek (OpenAI-compatible Chat API) to generate warm, elder-friendly copy:
   greeting, 3 concise life news items, 1 seasonal homestyle dish, 1 practical tip,
   and 1 conversational warm-up question for the group.
4. Renders an elder-friendly retina vertical poster PNG via headless Chrome + Pillow auto-crop.
5. Optionally sends the poster image + warm-up message to a WeChat chat/group via `wx`.

Requirements:
- Python 3.10+, Pillow (`pip install pillow`)
- Google Chrome / Chromium (for headless screenshot)
- Environment variable `DEEPSEEK_API_KEY` (or `--api-key`)
- Optional for sending: `agent-wechat` CLI (`wx`) running locally
"""

import argparse
import datetime
import json
import os
import subprocess
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

WMO_MAP = {
    0: ("晴", "☀️"),
    1: ("大部晴朗", "🌤️"),
    2: ("多云", "⛅"),
    3: ("阴", "☁️"),
    45: ("有雾", "🌫️"),
    48: ("冻雾", "🌫️"),
    51: ("毛毛雨", "🌦️"),
    53: ("小雨", "🌦️"),
    55: ("细雨", "🌧️"),
    61: ("小雨", "🌧️"),
    63: ("中雨", "🌧️"),
    65: ("大雨", "⛈️"),
    71: ("小雪", "🌨️"),
    73: ("中雪", "❄️"),
    75: ("大雪", "❄️"),
    80: ("阵雨", "🌦️"),
    81: ("阵雨", "🌧️"),
    82: ("强阵雨", "⛈️"),
    95: ("雷阵雨", "⛈️"),
}

WEEKDAYS = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]

DEFAULT_CONFIG = {
    "bot_name": "小管家",
    "cities": [
        {"name": "北京", "short": "北京", "tag": "家里", "lat": 39.904, "lon": 116.407},
        {"name": "上海", "short": "上海", "tag": "外地", "lat": 31.230, "lon": 121.474},
    ],
    "wx_server": "http://127.0.0.1:6174",
    "wx_account": "family-bot",
    "wx_token_file": "",
    "chrome_bin": "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
}


def load_config(config_path: str | None) -> dict:
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    if config_path:
        with open(config_path, encoding="utf-8") as f:
            user_cfg = json.load(f)
        cfg.update(user_cfg)
    return cfg


def fetch_weather(city: dict) -> dict:
    url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={city['lat']}&longitude={city['lon']}"
        f"&current=temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m"
        f"&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
        f"&timezone=Asia%2FShanghai&forecast_days=2"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "astrbot-wechat-kit/0.1"})
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.loads(r.read().decode("utf-8"))

    cur = data["current"]
    daily = data["daily"]
    code = int(daily["weather_code"][0])
    cond, icon = WMO_MAP.get(code, ("多云", "⛅"))
    tmax = round(daily["temperature_2m_max"][0])
    tmin = round(daily["temperature_2m_min"][0])
    tcur = round(cur["temperature_2m"])
    rain = int(daily["precipitation_probability_max"][0] or 0)
    hum = int(cur["relative_humidity_2m"])

    tips = []
    if rain >= 40:
        tips.append("出门记得带伞")
    if tmin <= 5:
        tips.append("早晚挺冷，穿厚羽绒/大衣")
    elif tmin <= 12:
        tips.append("早晚偏凉，多加件外套")
    elif tmax >= 28:
        tips.append("白天偏热，注意防晒补水")
    else:
        tips.append("体感挺舒服，正常穿衣")

    return {
        "name": city["name"],
        "short": city["short"],
        "tag": city["tag"],
        "cond": cond,
        "icon": icon,
        "tcur": tcur,
        "tmin": tmin,
        "tmax": tmax,
        "rain": rain,
        "hum": hum,
        "tip": "；".join(tips),
    }


def fetch_headlines(limit: int = 8) -> list[str]:
    queries = ["民生 生活 天气 交通", "健康 饮食 消费"]
    titles: list[str] = []
    for q in queries:
        url = f"https://cn.bing.com/news/search?q={urllib.parse.quote(q)}&format=rss&mkt=zh-CN"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=12) as r:
                xml_data = r.read()
            root = ET.fromstring(xml_data)
            for item in root.findall(".//item"):
                t = (item.findtext("title") or "").strip()
                if t and t not in titles:
                    titles.append(t)
                if len(titles) >= limit:
                    return titles
        except Exception:
            continue
    return titles


def generate_brief_content(
    api_key: str,
    api_base: str,
    model: str,
    bot_name: str,
    weathers: list[dict],
    headlines: list[str],
    today: datetime.date,
) -> dict:
    weather_desc = "\n".join(
        f"- {w['name']}（{w['tag']}）：{w['cond']}，当前{w['tcur']}°C，全天{w['tmin']}~{w['tmax']}°C，降水概率{w['rain']}%（{w['tip']}）"
        for w in weathers
    )
    news_desc = (
        "\n".join(f"- {h}" for h in headlines)
        if headlines
        else "（无外部头条，请结合当前季节写 3 条接地气的生活实用提醒）"
    )

    prompt = f"""今天是 {today.year}年{today.month}月{today.day}日（{WEEKDAYS[today.weekday()]}）。
你要为一个温馨的家庭微信群生成今天的「{bot_name}家庭早报」内容。

【实时天气】
{weather_desc}

【参考新闻标题】
{news_desc}

请严格返回如下 JSON（不要包含 ```json 代码块，只输出纯 JSON）：
{{
  "greeting": "一句温暖接地气的早安导语（20~35字，提到两地天气或季节感，像家里小辈说话）",
  "news": [
    {{"title": "简短标题（8~14字）", "summary": "大白话一句话说清重点（22~38字，挑民生/生活/健康/节令相关，爸妈看得懂）"}},
    {{"title": "简短标题（8~14字）", "summary": "大白话一句话说清重点（22~38字）"}},
    {{"title": "简短标题（8~14字）", "summary": "大白话一句话说清重点（22~38字）"}}
  ],
  "dish": {{
    "name": "今日推荐一道应季家常菜",
    "reason": "一句推荐理由或小窍门（18~30字）"
  }},
  "tip": "一条靠谱、不夸张的生活/健康小贴士（20~35字）",
  "warmup_msg": "发完早报图后在微信群紧跟的一句暖场互动话术（25~45字，松弛自然带1个emoji，抛出一个家里人随手就能回的问题）"
}}"""

    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7,
        "response_format": {"type": "json_object"},
    }
    req = urllib.request.Request(
        f"{api_base.rstrip('/')}/chat/completions",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        resp = json.loads(r.read().decode("utf-8"))
    content = resp["choices"][0]["message"]["content"].strip()
    return json.loads(content)


def build_html(bot_name: str, today: datetime.date, weathers: list[dict], content: dict) -> str:
    date_str = f"{today.year}年{today.month}月{today.day}日 · {WEEKDAYS[today.weekday()]}"
    cities_footer = " × ".join(w["name"].replace(" · ", "") for w in weathers)
    weather_cards = ""
    for w in weathers:
        weather_cards += f"""
        <div class="w-card">
          <div class="w-top">
            <span class="w-city">{w['name']}</span>
            <span class="w-tag">{w['tag']}</span>
          </div>
          <div class="w-main">
            <span class="w-icon">{w['icon']}</span>
            <span class="w-temp">{w['tmin']}° ~ {w['tmax']}°C</span>
            <span class="w-cond">{w['cond']}</span>
          </div>
          <div class="w-sub">当前 {w['tcur']}°C · 降水 {w['rain']}% · {w['tip']}</div>
        </div>
        """

    news_items = ""
    for item in content.get("news", [])[:3]:
        news_items += f"""
        <div class="news-item">
          <div class="dot"></div>
          <div class="news-body">
            <div class="news-title">{item['title']}</div>
            <div class="news-desc">{item['summary']}</div>
          </div>
        </div>
        """

    dish = content.get("dish", {})
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 750px;
    background: #F6F1E9;
    font-family: -apple-system, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
    color: #2B241D;
    padding: 28px;
  }}
  .poster {{
    background: #FFFDF9;
    border-radius: 28px;
    overflow: hidden;
    box-shadow: 0 12px 36px rgba(92, 62, 34, 0.10);
    border: 1px solid #EFE4D4;
  }}
  .header {{
    background: linear-gradient(135deg, #D96B43 0%, #E8945A 60%, #F2B872 100%);
    padding: 36px 34px 30px;
    color: #FFFDF9;
  }}
  .badge {{
    display: inline-block;
    background: rgba(255, 255, 255, 0.22);
    padding: 6px 14px;
    border-radius: 999px;
    font-size: 20px;
    font-weight: 600;
    letter-spacing: 1px;
    margin-bottom: 14px;
  }}
  .title {{
    font-size: 46px;
    font-weight: 800;
    letter-spacing: 2px;
    margin-bottom: 10px;
  }}
  .date {{ font-size: 22px; opacity: 0.94; font-weight: 500; }}
  .greeting-box {{
    margin: 26px 30px 0;
    background: #FDF5EC;
    border-left: 6px solid #D96B43;
    border-radius: 14px;
    padding: 20px 22px;
    font-size: 24px;
    line-height: 1.55;
    color: #5C3A21;
    font-weight: 500;
  }}
  .section {{ padding: 26px 30px 0; }}
  .sec-title {{
    font-size: 26px;
    font-weight: 800;
    color: #2B241D;
    margin-bottom: 16px;
    display: flex;
    align-items: center;
    gap: 10px;
  }}
  .sec-bar {{ width: 8px; height: 26px; background: #D96B43; border-radius: 4px; }}
  .weather-grid {{ display: flex; flex-direction: column; gap: 14px; }}
  .w-card {{
    background: #F9F6F0;
    border: 1px solid #ECE2D3;
    border-radius: 18px;
    padding: 20px 22px;
  }}
  .w-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 10px;
  }}
  .w-city {{ font-size: 25px; font-weight: 700; color: #2B241D; }}
  .w-tag {{
    font-size: 18px;
    background: #EFE4D4;
    color: #8C4E27;
    padding: 4px 12px;
    border-radius: 999px;
    font-weight: 600;
  }}
  .w-main {{ display: flex; align-items: baseline; gap: 14px; margin-bottom: 8px; }}
  .w-icon {{ font-size: 32px; }}
  .w-temp {{ font-size: 34px; font-weight: 800; color: #C8552E; }}
  .w-cond {{ font-size: 24px; font-weight: 600; color: #5C4B3B; }}
  .w-sub {{ font-size: 20px; color: #706050; line-height: 1.45; }}
  .timeline {{
    position: relative;
    padding-left: 26px;
    border-left: 3px solid #F0D5C5;
    margin-left: 8px;
    display: flex;
    flex-direction: column;
    gap: 20px;
  }}
  .news-item {{ position: relative; }}
  .dot {{
    position: absolute;
    left: -35px;
    top: 8px;
    width: 15px;
    height: 15px;
    border-radius: 50%;
    background: #D96B43;
    border: 3px solid #FFFDF9;
    box-shadow: 0 0 0 2px #F0D5C5;
  }}
  .news-title {{ font-size: 24px; font-weight: 700; color: #2B241D; margin-bottom: 6px; }}
  .news-desc {{ font-size: 21px; color: #5E5144; line-height: 1.55; }}
  .life-grid {{ display: flex; flex-direction: column; gap: 14px; }}
  .life-card {{
    background: #F4F7F2;
    border: 1px solid #DFEAE0;
    border-radius: 18px;
    padding: 18px 22px;
  }}
  .life-label {{ font-size: 20px; font-weight: 700; color: #3D6B48; margin-bottom: 6px; }}
  .life-val {{ font-size: 22px; color: #2E3B30; line-height: 1.5; }}
  .footer {{
    margin-top: 28px;
    padding: 22px 30px 28px;
    border-top: 1px dashed #E7D9C6;
    display: flex;
    justify-content: space-between;
    align-items: center;
    color: #9A8875;
    font-size: 19px;
  }}
  .stamp {{
    border: 2px solid #D96B43;
    color: #D96B43;
    padding: 4px 12px;
    border-radius: 8px;
    font-weight: 700;
    font-size: 18px;
  }}
</style>
</head>
<body>
  <div class="poster">
    <div class="header">
      <div class="badge">{bot_name} · 每日家庭早报</div>
      <div class="title">早安，家人</div>
      <div class="date">{date_str}</div>
    </div>
    <div class="greeting-box">{content.get("greeting", "早安呀，今天也要好好吃饭、注意保暖！")}</div>
    <div class="section">
      <div class="sec-title"><span class="sec-bar"></span>双城天气</div>
      <div class="weather-grid">{weather_cards}</div>
    </div>
    <div class="section">
      <div class="sec-title"><span class="sec-bar"></span>今日生活简讯</div>
      <div class="timeline">{news_items}</div>
    </div>
    <div class="section">
      <div class="sec-title"><span class="sec-bar"></span>吃点啥 &amp; 小贴士</div>
      <div class="life-grid">
        <div class="life-card">
          <div class="life-label">🍲 今日家常菜：{dish.get("name", "萝卜炖排骨")}</div>
          <div class="life-val">{dish.get("reason", "热乎暖胃，做法简单，全家都爱喝汤。")}</div>
        </div>
        <div class="life-card" style="background:#FDF7F0;border-color:#F0E0CC;">
          <div class="life-label" style="color:#A65628;">💡 生活小贴士</div>
          <div class="life-val" style="color:#4F3824;">{content.get("tip", "早起先喝半杯温水，出门记得顺手检查钥匙和手机。")}</div>
        </div>
      </div>
    </div>
    <div class="footer">
      <span>{cities_footer} · {bot_name}每日播报</span>
      <span class="stamp">早安打卡</span>
    </div>
  </div>
</body>
</html>"""


def render_png(chrome_bin: str, html_path: Path, png_path: Path) -> None:
    raw_png = png_path.with_suffix(".raw.png")
    cmd = [
        chrome_bin,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--force-device-scale-factor=2",
        "--window-size=750,2200",
        f"--screenshot={raw_png}",
        html_path.as_uri(),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    from PIL import Image

    img = Image.open(raw_png).convert("RGB")
    bg = img.getpixel((5, img.height - 5))
    w, h = img.size
    bottom = h - 1
    while bottom > 100:
        row_diff = any(
            abs(img.getpixel((x, bottom))[0] - bg[0]) > 8
            or abs(img.getpixel((x, bottom))[1] - bg[1]) > 8
            or abs(img.getpixel((x, bottom))[2] - bg[2]) > 8
            for x in range(0, w, 10)
        )
        if row_diff:
            break
        bottom -= 2
    crop_h = min(h, bottom + 56)
    img.crop((0, 0, w, crop_h)).save(png_path, "PNG")
    raw_png.unlink(missing_ok=True)


def send_to_wechat(cfg: dict, chat_id: str, png_path: Path, warmup_msg: str) -> None:
    base = [
        "wx",
        "messages",
        "send",
        "--account",
        cfg["wx_account"],
        "--server",
        cfg["wx_server"],
    ]
    if cfg.get("wx_token_file"):
        base += ["--token-file", cfg["wx_token_file"]]
    base += ["--to", chat_id]
    subprocess.run(base + ["--image", str(png_path)], check=True)
    if warmup_msg:
        subprocess.run(base + ["--text", warmup_msg], check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate and optionally send a family morning brief poster")
    parser.add_argument("--config", help="Path to morning_brief.json config file")
    parser.add_argument("--out-dir", default="./output", help="Output directory for HTML and PNG")
    parser.add_argument("--api-key", default=os.environ.get("DEEPSEEK_API_KEY", ""), help="DeepSeek API key")
    parser.add_argument("--api-base", default=os.environ.get("DEEPSEEK_API_BASE", "https://api.deepseek.com/v1"))
    parser.add_argument("--model", default="deepseek-chat")
    parser.add_argument("--send-to", default="", help="Optional WeChat chat/group ID (e.g. xxx@chatroom)")
    parser.add_argument("--open", action="store_true", help="Open generated PNG after rendering (macOS)")
    args = parser.parse_args()

    if not args.api_key:
        raise SystemExit("Missing API key: set DEEPSEEK_API_KEY or pass --api-key")

    cfg = load_config(args.config)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    today = datetime.date.today()
    weathers = [fetch_weather(c) for c in cfg["cities"]]
    headlines = fetch_headlines()
    content = generate_brief_content(
        args.api_key, args.api_base, args.model, cfg["bot_name"], weathers, headlines, today
    )

    stem = f"family_brief_{today.isoformat()}"
    html_path = out_dir / f"{stem}.html"
    png_path = out_dir / f"{stem}.png"

    html_path.write_text(build_html(cfg["bot_name"], today, weathers, content), encoding="utf-8")
    render_png(cfg["chrome_bin"], html_path, png_path)

    print(f"POSTER_PNG: {png_path}")
    print(f"WARMUP_MSG: {content.get('warmup_msg', '')}")

    if args.open:
        subprocess.run(["open", str(png_path)], check=False)
    if args.send_to:
        send_to_wechat(cfg, args.send_to, png_path, content.get("warmup_msg", ""))
        print(f"SENT_TO: {args.send_to}")


if __name__ == "__main__":
    main()
