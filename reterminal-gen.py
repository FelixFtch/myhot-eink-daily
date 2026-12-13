#!/usr/bin/env python3
"""800×480 1-bit 单色电子墨水屏日报面板渲染器（适配 Seeed reTerminal E1001 / TRMNL / 7.5" ePaper）。

字体体系（assets/fonts/，按当期面板实际出现的字符由 fonttools 动态子集化为内嵌 woff2）：
  Masthead = DM Serif Display（报头拉丁展示衬线）
  Mono     = Space Mono Bold（仓库名 / 数字 / 时间，等宽代码质感）
  SerifCJK = 思源宋体 Noto Serif SC 700（中文主标题，与报头衬线呼应）
  正文摘要 = 系统无衬线黑体（高对比度小字号阅读优先）

产出目录（默认 ./reterminal-panels/）：
  p1..p3.{html,png,xml}  GitHub 日榜 / Python 榜 / 周榜 Top 5
  p4.{html,png,xml}      全站最新行业精选 Top 5
  proj-1..5.{html,png}   单项目深度焦点大版面（含 AI 评分能量条 + 仓库直达二维码）

用法：
  python3 reterminal-gen.py                       # 生产模式：读取 Docker PostgreSQL + 本地 RSSHub (:1200)
  python3 reterminal-gen.py --demo --out /tmp/out # 离线演示/自测模式：无需数据库，使用内置样本渲染全套 HTML/RSS/1-bit PNG
"""
import argparse
import base64
import json
import os
import shutil
import string
import subprocess
import sys
import textwrap
from datetime import datetime, timezone
from email.utils import format_datetime
from hashlib import sha1
from html import escape
from io import BytesIO
from pathlib import Path

import qrcode
import qrcode.image.svg
from fontTools.subset import Options, Subsetter, load_font, save_font

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / ".fontcache"
FONTS = ROOT / "assets" / "fonts"
SITE = os.environ.get("SITE_URL", "http://localhost:3000").rstrip("/")
RSSHUB_URL = os.environ.get("RSSHUB_HOST_URL", f"http://127.0.0.1:{os.environ.get('RSSHUB_PORT', '1200')}").rstrip("/")
PANEL_TZ = os.environ.get("PANEL_TZ", "Asia/Shanghai")
BRAND = os.environ.get("PANEL_BRAND", "MyHOT DAILY")
MOTTO = os.environ.get("PANEL_MOTTO", "每日开源精选")
ASCII = string.ascii_letters + string.digits + " .:/-_+#%—"
CJK_PUNCT = "，。：；、！？（）《》「」“”‘’…—·％"


def font_face(family: str, ttf: str, text: str, weight: int = 700) -> str:
    """将 TTF 按当页实际用到的字符子集化为 woff2 并内嵌为 base64 @font-face（按哈希缓存）。"""
    CACHE.mkdir(exist_ok=True)
    key = sha1((ttf + text).encode()).hexdigest()[:16]
    cached = CACHE / f"{family}-{key}.b64"
    if cached.exists():
        data = cached.read_text()
    else:
        opts = Options()
        opts.flavor = "woff2"
        opts.layout_features = []
        opts.name_IDs = [1, 2]
        opts.notdef_outline = True
        font = load_font(str(FONTS / ttf), opts)
        ss = Subsetter(opts)
        ss.populate(text="".join(sorted(set(text))))
        ss.subset(font)
        buf = BytesIO()
        save_font(font, buf, opts)
        data = base64.b64encode(buf.getvalue()).decode()
        cached.write_text(data)
    return (
        f"@font-face{{font-family:'{family}';font-weight:{weight};font-display:block;"
        f"src:url(data:font/woff2;base64,{data}) format('woff2')}}"
    )


def build_sql(tz: str) -> str:
    safe_tz = "".join(c for c in tz if c.isalnum() or c in "/_+-") or "Asia/Shanghai"
    return f"""
select json_build_object(
 'daily',   (select coalesce(json_agg(x),'[]') from (select p.title t, coalesce(p.original_title,'') orig, coalesce(p.summary,'') s, p.score sc, p.url u, p.timeline_at at time zone '{safe_tz}' ts from publications p where p.source_id='github-trending-daily'   order by p.timeline_at desc limit 300) x),
 'python',  (select coalesce(json_agg(x),'[]') from (select p.title t, coalesce(p.original_title,'') orig, coalesce(p.summary,'') s, p.score sc, p.url u, p.timeline_at at time zone '{safe_tz}' ts from publications p where p.source_id='github-trending-python' order by p.timeline_at desc limit 300) x),
 'weekly',  (select coalesce(json_agg(x),'[]') from (select p.title t, coalesce(p.original_title,'') orig, coalesce(p.summary,'') s, p.score sc, p.url u, p.timeline_at at time zone '{safe_tz}' ts from publications p where p.source_id='github-trending-weekly' order by p.timeline_at desc limit 300) x),
 'latest',  (select coalesce(json_agg(x),'[]') from (select p.title t, coalesce(p.original_title,'') orig, coalesce(p.summary,'') s, p.score sc, p.url u, p.timeline_at at time zone '{safe_tz}' ts from publications p join sources s0 on s0.id=p.source_id where p.source_id not like 'github%%' order by p.timeline_at desc limit 5) x),
 'selected',(select coalesce(json_agg(x),'[]') from (select p.title t, coalesce(p.original_title,'') orig, coalesce(p.summary,'') s, p.score sc, p.url u, p.timeline_at at time zone '{safe_tz}' ts from publications p where p.selected and p.seat order by p.timeline_at desc limit 5) x)
)::text;
"""


BASE_CSS = """
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:800px;height:480px;overflow:hidden;background:#fff;color:#000;
font-family:-apple-system,"PingFang SC","Noto Sans SC",sans-serif}
.page{width:800px;height:480px;padding:16px 30px 12px;display:flex;flex-direction:column}
.masthead{display:flex;justify-content:space-between;align-items:baseline;
padding-bottom:6px;border-bottom:3px solid #000}
.brand{font-family:'Masthead',serif;font-size:27px;font-weight:400;letter-spacing:.015em}
.motto{font-size:12px;font-weight:600;letter-spacing:.42em;margin-right:-.42em;margin-left:14px}
.stamp{font-family:'Mono',monospace;font-size:13px;font-weight:700}
.mast-sub{height:1px;background:#000;margin:2px 0 0}
.kicker{display:flex;align-items:center;justify-content:center;gap:14px;margin-top:13px}
.kicker::before,.kicker::after{content:"";height:1px;background:#000;width:110px}
.kicker b{font-family:'Mono',monospace;font-size:12.5px;font-weight:700;
letter-spacing:.3em;margin-right:-.3em}
.repo{font-family:'Mono',monospace;font-size:40px;line-height:1.12;font-weight:700;
text-align:center;margin-top:8px;letter-spacing:-.01em;overflow-wrap:anywhere}
.dek{font-family:'SerifCJK',serif;font-size:22px;line-height:1.42;font-weight:700;
text-align:center;margin-top:7px;overflow-wrap:anywhere}
.main{flex:1;min-height:0;display:flex;flex-direction:column;justify-content:center;
padding:6px 10px 0}
.summary{font-size:17.5px;line-height:1.68;text-align:justify;overflow-wrap:anywhere;
display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:5;overflow:hidden}
.footer{border-top:2px solid #000;margin-top:8px;padding-top:12px;display:flex;
align-items:center;justify-content:space-between}
.score{border:3px solid #000;padding:8px 18px 9px;text-align:center;min-width:136px}
.score .lab{font-size:11px;font-weight:800;letter-spacing:.25em;margin-right:-.25em}
.score .num{font-family:'Mono',monospace;font-size:31px;line-height:1;font-weight:700;
margin-top:3px}
.score .num span{font-size:13px;font-weight:600}
.action{display:flex;align-items:center;gap:14px}
.action .text{text-align:right}
.action .hint{font-size:11px;font-weight:800;letter-spacing:.25em;margin-right:-.25em}
.action .url{font-family:'Mono',monospace;font-size:13.5px;font-weight:700;margin-top:5px;
overflow-wrap:anywhere}
.qr{width:104px;height:104px;border:2px solid #000;padding:5px;background:#fff;flex:none}
.qr svg{display:block;width:100%;height:100%}
.statusbar{background:#000;color:#fff;display:flex;justify-content:space-between;
align-items:center;padding:5px 12px;font-family:'Mono',monospace;font-size:11.5px;
font-weight:700;letter-spacing:.08em;flex:none}
.statusbar .led{display:inline-block;width:8px;height:8px;background:#fff;margin-right:8px;
vertical-align:baseline}
.meter{display:flex;gap:2px;margin-top:7px;justify-content:center}
.meter i{width:8px;height:9px;border:1.5px solid #000;display:block}
.meter i.on{background:#000}
.rankbox{font-family:'Mono',monospace;font-size:21px;font-weight:700;width:42px;height:42px;
border:2px solid #000;display:flex;align-items:center;justify-content:center;flex:none;
line-height:1}
"""


def find_browser() -> str | None:
    env_bin = os.environ.get("CHROMIUM_BIN")
    if env_bin and Path(env_bin).exists():
        return env_bin
    for name in ("chromium", "chromium-browser", "google-chrome"):
        found = shutil.which(name)
        if found:
            return found
    for mac_app in (
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
    ):
        if Path(mac_app).exists():
            return mac_app
    return None


CHROMIUM = find_browser()


def meter(score: int, segs: int = 12) -> str:
    on = round(max(0, min(100, score)) / 100 * segs)
    return '<div class="meter">' + "".join(f'<i class="{"on" if i < on else ""}"></i>' for i in range(segs)) + "</div>"


def statusbar(left: str, right: str) -> str:
    return (
        '<div class="statusbar"><span><span class="led"></span>'
        + escape(left)
        + "</span><span>"
        + escape(right)
        + "</span></div>"
    )


def render_png(out_dir: Path, html_name: str) -> None:
    """无头 Chromium 将 HTML 截为 800×480 PNG，再用 Pillow 阈值化为纯净 1-bit 黑白位图。"""
    if not CHROMIUM:
        print("⚠ 未检测到 Chromium/Chrome，跳过 PNG 光栅化（HTML 与 RSS 已生成）", file=sys.stderr)
        return
    png = out_dir / html_name.replace(".html", ".png")
    subprocess.run(
        [
            CHROMIUM,
            "--headless",
            "--no-sandbox",
            "--disable-gpu",
            "--hide-scrollbars",
            "--force-device-scale-factor=1",
            # Linux Chromium 无头窗口边框会吃掉 87px 高度（567 -> 实际视口 480），出图后统一精确裁至 800×480。
            "--window-size=800,567",
            "--user-data-dir=/tmp/myhot-eink-chrome",
            f"--screenshot={png}",
            "--virtual-time-budget=4000",
            (out_dir / html_name).resolve().as_uri(),
        ],
        capture_output=True,
        check=True,
    )
    from PIL import Image

    img = Image.open(png).convert("L")
    if img.size != (800, 480):
        img = img.crop((0, 0, 800, 480))
    img.point(lambda x: 255 if x > 160 else 0, "1").save(png, optimize=True)


PROJECT_PAGE = """<!doctype html><html lang="zh"><head><meta charset="utf-8">
<meta name="viewport" content="width=800"><title>{repo}</title>
<style>{fonts}
{css}</style></head><body>
<div class="page">
<header class="masthead">
  <div style="display:flex;align-items:baseline"><span class="brand">{brand}</span>
    <span class="motto">{motto}</span></div>
  <div class="stamp">LISTED {found_at}</div>
</header>
<div class="mast-sub"></div>
<div class="kicker"><b>NO.{rank} / FEATURED PROJECT 本期焦点</b></div>
<h1 class="repo">{repo}</h1>
<p class="dek">{title_zh}</p>
<div class="main"><p class="summary">{summary_zh}</p></div>
<footer class="footer">
  <div class="score"><div class="lab">综合评分 SCORE</div>
    <div class="num">{score_disp}<span> {score_unit}</span></div>{meter}</div>
  <div class="action">
    <div class="text"><div class="hint">扫码进仓库 SCAN</div><div class="url">{short_url}</div></div>
    <div class="qr">{qr}</div>
  </div>
</footer>
{statusbar}
</div>
</body></html>"""

LIST_PAGE = """<!doctype html><html lang="zh"><head><meta charset="utf-8">
<meta name="viewport" content="width=800"><title>{title}</title>
<style>{fonts}
{css}
.section{{display:flex;justify-content:space-between;align-items:baseline;margin:11px 0 9px}}
.section h1{{font-family:'SerifCJK',serif;font-size:24px;font-weight:700;letter-spacing:.02em}}
.section .sub{{font-family:'Mono',monospace;font-size:12px;font-weight:700;letter-spacing:.18em}}
ol{{list-style:none;flex:1;display:flex;flex-direction:column;justify-content:flex-start;gap:10px}}
li{{display:flex;gap:13px;align-items:flex-start;padding:3px 0}}
.body{{flex:1;min-width:0}}
.head{{font-family:'SerifCJK',serif;font-size:19.5px;font-weight:700;line-height:1.3;margin-bottom:2px}}
.sum{{font-size:13.5px;line-height:1.35}}
</style></head><body>
<div class="page">
<header class="masthead">
  <div style="display:flex;align-items:baseline"><span class="brand">{brand}</span>
    <span class="motto">{motto}</span></div>
  <div class="stamp">{when}</div>
</header>
<div class="mast-sub"></div>
<div class="section"><h1>{title}</h1><span class="sub">{sub}</span></div>
<ol>{items}</ol>
{statusbar}
</div>
</body></html>"""

LI = """<li><span class="rankbox">{rank}</span><div class="body">
<div class="head">{head}</div><div class="sum">{sum}</div></div></li>"""

RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
<title>{title}</title><link>{link}</link><description>{desc}</description>
{items}</channel></rss>"""

RSS_ITEM = """<item><title>{title}</title><link>{link}</link>
<description>{desc}</description><pubDate>{date}</pubDate></item>"""

FEED_ROUTES = {"daily": "daily/any", "python": "daily/python", "weekly": "weekly/any"}
DEMO_FIXTURE_PATH = ROOT / "assets" / "eink-demo-fixture.json"


def rows(items: list) -> list[dict]:
    def parse(r: dict) -> dict:
        ts = r.get("ts")
        ts_str = ts.replace(" ", "T") if isinstance(ts, str) else ts
        try:
            dt = datetime.fromisoformat(str(ts_str))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
        except ValueError:
            dt = datetime.now(timezone.utc)
        return {**r, "dt": dt}

    return [parse(r) for r in items]


def head_of(r: dict) -> str:
    return escape(r.get("t") or r.get("orig") or r.get("u") or "")


def sum_of(r: dict, n: int = 78) -> str:
    return escape(textwrap.shorten(r.get("s") or r.get("orig") or "", width=n, placeholder="…"))


def fonts_for(items_text_cjk: str, mono_extra: str = "") -> str:
    return "\n".join([
        font_face("Masthead", "DMSerifDisplay-Regular.ttf", BRAND, 400),
        font_face("Mono", "SpaceMono-Bold.ttf", ASCII + mono_extra, 700),
        font_face("SerifCJK", "NotoSerifSC-700.ttf", MOTTO + items_text_cjk + CJK_PUNCT, 700),
    ])


def qr_svg(url: str) -> str:
    img = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, border=2)
    buf = BytesIO()
    img.save(buf)
    return buf.getvalue().decode("utf-8")


def board_rows(key: str, db_items: list, offline: bool = False) -> list[dict]:
    """按 RSSHub 实时榜单名次排序并用数据库里的本地 GPU 中文摘要/评分回填；离线时退回数据库列表。"""
    if offline:
        return rows(db_items)
    import re as _re
    import urllib.request
    from html import unescape as _unesc

    try:
        with urllib.request.urlopen(f"{RSSHUB_URL}/github/trending/{FEED_ROUTES[key]}", timeout=20) as r:
            xml = r.read().decode("utf-8")
    except Exception:
        return rows(db_items)
    by_url = {r["u"]: r for r in db_items}
    out = []
    for it in _re.findall(r"<item>(.*?)</item>", xml, _re.S):
        link = _re.search(r"<link>([^<]+)</link>", it)
        if not link:
            continue
        url = link.group(1).strip()
        title = _re.search(r"<title>([^<]*)</title>", it)
        desc = _re.search(r"<description>(.*?)</description>", it, _re.S)
        d = _re.sub(r"<[^>]+>", " ", _unesc(desc.group(1))) if desc else ""
        row = dict(by_url.get(url) or {})
        row["u"] = url
        row.setdefault("orig", (_unesc(title.group(1)).strip() if title else "") or url.rsplit("/", 1)[-1])
        row.setdefault("t", "")
        row.setdefault("s", " ".join(d.split())[:160])
        row.setdefault("sc", 0)
        row.setdefault("ts", None)
        st = _re.search(r"Stars:\s*([\d,]+)", d)
        fk = _re.search(r"Forks:\s*([\d,]+)", d)
        row.setdefault("st", st.group(1) if st else "")
        row.setdefault("fk", fk.group(1) if fk else "")
        out.append(row)
    return rows(out) if out else rows(db_items)


def write_list_page(out_dir: Path, fname: str, title: str, sub: str, items: list[dict], foot: str, unit: str = "REPOS") -> None:
    cjk = title + "".join((r.get("t") or "") for r in items)
    fonts = fonts_for(cjk)
    lis = "".join(LI.format(rank=i + 1, head=head_of(r), sum=sum_of(r)) for i, r in enumerate(items))
    html = LIST_PAGE.format(
        fonts=fonts,
        css=BASE_CSS,
        brand=escape(BRAND),
        motto=escape(MOTTO),
        when=datetime.now().strftime("%m-%d %H:%M"),
        title=escape(title),
        sub=escape(sub),
        items=lis,
        statusbar=statusbar(f"{sub} · {len(items)} {unit}", f"{BRAND} / {foot}"),
    )
    (out_dir / fname).write_text(html, "utf-8")


def write_feed(out_dir: Path, name: str, title: str, items: list[dict]) -> None:
    now_items = "".join(
        RSS_ITEM.format(
            title=escape(f'{r["t"]}（{r["orig"]}）' if r.get("orig") and r.get("orig") != r.get("t") and r.get("t") else (r.get("t") or r.get("orig") or "")),
            link=escape(r["u"]),
            desc=escape(r.get("s") or ""),
            date=format_datetime(r["dt"]),
        )
        for r in items
    )
    (out_dir / name).write_text(
        RSS.format(title=escape(title), link=escape(SITE), desc=f"{BRAND} E-Ink Panels", items=now_items),
        "utf-8",
    )


def load_data(args: argparse.Namespace) -> tuple[dict, bool]:
    if args.demo:
        demo = json.loads(DEMO_FIXTURE_PATH.read_text("utf-8"))
        demo["python"] = demo["python"] or demo["daily"]
        demo["weekly"] = demo["weekly"] or demo["daily"]
        return demo, True
    if args.fixture:
        return json.loads(Path(args.fixture).read_text("utf-8")), True
    raw = subprocess.run(
        ["docker", "compose", "exec", "-T", "db", "psql", "-U", "aihot", "-d", "aihot", "-t", "-A", "-c", build_sql(PANEL_TZ)],
        capture_output=True,
        text=True,
        cwd=ROOT,
        check=True,
    ).stdout.strip()
    return json.loads(raw), False


def main() -> int:
    parser = argparse.ArgumentParser(description="Render 800×480 1-bit E-Ink daily digest panels.")
    parser.add_argument("--out", default=str(ROOT / "reterminal-panels"), help="Output directory for HTML/PNG/RSS panels")
    parser.add_argument("--demo", action="store_true", help="Render offline using built-in sample dataset")
    parser.add_argument("--fixture", help="Render offline using a custom JSON fixture file")
    parser.add_argument("--no-png", action="store_true", help="Skip headless Chromium PNG rasterization")
    args = parser.parse_args()

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    data, offline = load_data(args)
    pool = data.get("daily", []) + data.get("python", []) + data.get("weekly", [])

    boards = [
        ("daily", "p1.html", "GitHub 日榜", "DAILY / ALL LANGS"),
        ("python", "p2.html", "GitHub Python 榜", "DAILY / PYTHON"),
        ("weekly", "p3.html", "GitHub 周榜", "WEEKLY / ALL LANGS"),
    ]
    for key, fname, title, sub in boards:
        items = board_rows(key, data.get(key) or pool, offline=offline)[:5]
        write_list_page(out_dir, fname, title, sub, items, "GITHUB TRENDING / 每2小时滚动", unit="REPOS")
        write_feed(out_dir, fname.replace(".html", ".xml"), f"{title} Top 5", items)

    site_short = BRAND.split()[0] if BRAND.strip() else "MyHOT"
    latest = rows(data.get("latest") or data.get("selected") or [])[:5]
    write_list_page(out_dir, "p4.html", f"{site_short} 最新动态", "LATEST / ALL TOPICS", latest, "全部动态 / 30分钟刷新", unit="ITEMS")
    write_feed(out_dir, "p4.xml", f"{site_short} 最新 5 条", latest)

    top = board_rows("daily", pool, offline=offline)[:5]
    for i, r in enumerate(top, 1):
        short = r["u"].replace("https://", "").replace("http://", "").rstrip("/")
        fonts = fonts_for("本期焦点综合评分待评" + (r.get("t") or ""), mono_extra=short)
        score = int(float(r.get("sc") or 0))
        scored = score > 0
        (out_dir / f"proj-{i}.html").write_text(
            PROJECT_PAGE.format(
                fonts=fonts,
                css=BASE_CSS,
                brand=escape(BRAND),
                motto=escape(MOTTO),
                repo=escape(r.get("orig") or r["u"].rsplit("/", 1)[-1]),
                title_zh=escape(r.get("t") or "等待本地 GPU 模型生成中文标题…"),
                summary_zh=escape(r.get("s") or ""),
                score_disp=str(score) if scored else "—",
                score_unit="/100" if scored else "PENDING",
                rank=i,
                meter=meter(score),
                found_at=r["dt"].strftime("%m-%d %H:%M"),
                short_url=escape(short),
                qr=qr_svg(r["u"]),
                statusbar=statusbar(
                    f"GITHUB TRENDING/DAILY · RANK {i}/{len(top)}",
                    f"STARS {r.get('st') or '—'} · FORKS {r.get('fk') or '—'}" if r.get("st") else f"{BRAND} / E-INK EDITION",
                ),
            ),
            "utf-8",
        )

    if not args.no_png:
        for name in [f"p{i}.html" for i in range(1, 5)] + [f"proj-{i}.html" for i in range(1, len(top) + 1)]:
            render_png(out_dir, name)

    index = "<!doctype html><meta charset=utf-8><h2>E-Ink Daily Panels (800×480 1-bit)</h2><ul>" + "".join(
        f'<li><a href="{f}">{f}</a></li>'
        for f in sorted(p.name for p in out_dir.iterdir() if p.suffix and p.name != "index.html")
    ) + "</ul>"
    (out_dir / "index.html").write_text(index, "utf-8")
    sizes = {p.name: max(1, p.stat().st_size // 1024) for p in sorted(list(out_dir.glob("*.html")) + list(out_dir.glob("*.png")))}
    print(f"✓ {datetime.now().strftime('%H:%M')} " + " ".join(f"{k}:{v}K" for k, v in sizes.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
