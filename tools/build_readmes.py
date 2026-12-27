"""Generate all profile READMEs with python tools/build_readmes.py.

The banner and the contact scene are films of 3D bricks from tools/bricks (see build.cjs there). The project menu shows
small still pictures from tools/project_pictures.py.
The daily "Taipei by contributions" animation is tools/render_city.py.
"""

from __future__ import annotations

from html import escape
from pathlib import Path

from render_city import LINES

ROOT = Path(__file__).resolve().parents[1]
EMAIL = "niansia930202@gmail.com"
REPO = "https://github.com/niansia/niansia/blob/main"
BRICKS = "assets/readme/bricks"
CITY = "https://raw.githubusercontent.com/niansia/niansia/output/taipei"
# Where GitHub's text column is too narrow for the desktop picture: phones, and
# tablets that already show the profile sidebar.
NARROW = ("(max-width: 560px)", "(min-width: 768px) and (max-width: 900px)")
FILES = {"en": "README.md", "zh-TW": "README.zh-TW.md", "zh-CN": "README.zh-CN.md"}
LANGUAGES = {"zh-TW": "繁體中文", "zh-CN": "简体中文", "en": "English"}
BASE = "https://niansia.com/"

# The menu: picture and name open the project on niansia.com, "Code" the repository. One short line each.
PROJECTS = [
    {"id": "zerostel", "name": "Zerostel", "repo": "zerostel/zerostel", "path": "p/zerostel/{suffix}",
     "en": "Track an AI coding agent’s edits and undo a change with one command.",
     "zh-TW": "記錄 AI 改過的程式碼，改壞了就用一行指令復原。",
     "zh-CN": "记录 AI 对代码的修改，改错了就用一条命令恢复。"},
    {"id": "lumigrid", "name": "LumiGrid", "repo": "niansia/LumiGrid", "path": "lab/lumigrid/?lang={lang}",
     "en": "Recover detail in low-light photos right in your browser.",
     "zh-TW": "找回夜景暗處的細節，在瀏覽器裡就能比較前後。",
     "zh-CN": "找回夜景暗处的细节，在浏览器里就能对比前后。"},
    {"id": "taiwan-exam", "name": "Taiwan Exam", "repo": "niansia/taiwan-exam", "path": "exams/{suffix}",
     "en": "Generate a mock GSAT for Taiwan, re-solve it with the answers hidden, then export the paper and solutions.",
     "zh-TW": "讓 AI 出學測模擬考，先遮住答案重解一遍，確認沒問題再輸出題本和詳解兩份 PDF。",
     "zh-CN": "让 AI 出学测模拟卷，先遮住答案重做一遍，确认没问题再生成试卷和详解两份 PDF。"},
    {"id": "adversarial-lab", "name": "Adversarial Lab", "repo": "niansia/adversarial-lab", "path": "lab/adversarial/?lang={lang}",
     "en": "Fool a digit classifier with faint noise, then see how adversarial training resists it.",
     "zh-TW": "用淡淡的雜訊騙過辨識數字的模型，再看對抗訓練怎麼擋。",
     "zh-CN": "用淡淡的噪声骗过识别数字的模型，再看对抗训练怎么挡。"},
    {"id": "chromarecover", "name": "ChromaRecover", "repo": "niansia/ChromaRecover", "path": "lab/chromarecover/?lang={lang}",
     "en": "Reveal shapes hidden in subtle color differences, on your own device.",
     "zh-TW": "找出藏在細微色差裡的形狀，圖片不會離開你的裝置。",
     "zh-CN": "找出藏在细微色差里的形状，图片不会离开你的设备。"},
    {"id": "kcrashlab", "name": "KCrashLab", "repo": "niansia/KCrashLab", "path": "p/kcrashlab/{suffix}",
     "en": "Simulate Windows driver failures and check the evidence from each run.",
     "zh-TW": "模擬 Windows 驅動程式故障，讓每次實驗的結果都能獨立驗證。",
     "zh-CN": "模拟 Windows 驱动故障，让每次实验的结果都能独立验证。"},
]

T = {
    "en": {
        "alt": "Niansia · AI security and computer vision. Yuki at her desk above Taipei, built from more than 20,000 bricks. They scatter into a whirl, become a white cat that says meow, and build the scene again.",
        "nav": ["Projects", "Research", "Blog"],
        "about": "I’m **Niansia**, a computer science master’s student at **NYCU** in Taiwan, currently on a one-year leave. I studied computer science at **Yuan Ze University**.",
        "focus": "I study **AI security, computer vision and vision-language models**. I like to turn model failures into experiments other people can reproduce. I plan to submit to ICCV and COLM 2027.",
        "featured": "Projects", "code": "Code", "all": "All projects and demos →",
        "notes": "Research interests and project notes",
        "research": "I’m interested in how multimodal models reason, what they remember and when they fail. I work on robustness, content integrity and evaluations that others can audit.",
        "results": "LumiGrid combines luminance-guided curve grids with NAFNet. It reached 24.57 dB on held-out NTIRE 2025 images, up 8.1 dB from my original course project.",
        "released": "I released Taiwan Exam on September 28, 2026 and Zerostel on October 5, 2026.",
        "yuki": "On [niansia.com]({site}), you can ask Yuki about my work. Her model runs in your browser.",
        "tools": "Tools & activity",
        "city": "Taipei drawn from my GitHub contributions. Each building is a month, each window is a day, and Yuki the white cat hops across the roofs as the lights come on. The metro map below shows my tools: {tools}.",
        "key": "Each building is a month and each window is a day, lit if I contributed. Taipei 101 changes color with the weekday, as the real one does, and the metro below runs through the tools I use. Redrawn daily.",
        "contact": "Get in touch",
        "invite": "Want to read a paper together, reproduce a result or build a benchmark? I’d love to hear from you.",
        "signal": "Yuki and her cat self stand on a brick plate that says hi. A letter flies into the mailbox and hearts pop up.",
    },
    "zh-TW": {
        "alt": "Niansia · AI 安全與電腦視覺。兩萬多塊積木拼成的 Yuki 坐在能看見台北 101 的書桌旁；積木散開捲成漩渦，變成一隻喵喵叫的白貓，再拼回原來的畫面。",
        "nav": ["作品集", "研究", "部落格"],
        "about": "我是 **Niansia**，畢業於**元智大學資訊工程學系**，現為**陽明交通大學資訊工程碩士生**，目前休學一年。",
        "focus": "我研究 **AI 安全、電腦視覺與視覺語言模型**。遇到模型出錯時，我喜歡把它整理成別人也能重現的實驗。打算投稿 ICCV 和 COLM 2027。",
        "featured": "作品", "code": "原始碼", "all": "全部作品與互動展示 →",
        "notes": "研究方向與專案筆記",
        "research": "我好奇多模態模型怎麼推理、記得什麼，又在什麼情況下出錯。研究也涵蓋模型穩健性、內容完整性，以及如何讓別人檢查評估過程。",
        "results": "LumiGrid 結合亮度引導的曲線網格與 NAFNet，在 NTIRE 2025 保留測試影像上達到 24.57 dB，比原本的課堂專案高出 8.1 dB。",
        "released": "我在 2026 年 9 月 28 日公開 Taiwan Exam，10 月 5 日公開 Zerostel。",
        "yuki": "想多認識我的作品，可以到 [niansia.com]({site}) 找 Yuki 聊聊。她用的模型就在你的瀏覽器裡執行。",
        "tools": "工具與足跡",
        "city": "用我的 GitHub 貢獻畫成的台北。一棟樓是一個月，一扇窗是一天，白貓 Yuki 在屋頂間跳躍，燈一扇扇亮起。下方的捷運路線圖是我用的工具：{tools}。",
        "key": "一棟樓是一個月，一扇窗是一天，有貢獻的日子就亮燈。101 的燈色跟真的一樣，每天換一種；底下的捷運線是我常用的工具。這張圖每天重畫。",
        "contact": "聯絡與合作",
        "invite": "想一起讀論文、重現實驗，或設計一套評測嗎？歡迎寫信給我，我每封都會讀喵。",
        "signal": "Yuki 和白貓站在寫著 HI! 的積木底板上，一封信飛進信箱，愛心一顆顆冒出來。",
    },
    "zh-CN": {
        "alt": "Niansia · AI 安全与计算机视觉。两万多块积木拼成的 Yuki 坐在能看见台北 101 的书桌旁；积木散开卷成漩涡，变成一只喵喵叫的白猫，再拼回原来的画面。",
        "nav": ["作品集", "研究", "博客"],
        "about": "我是 **Niansia**，毕业于**元智大学资讯工程学系**，现为**阳明交通大学资讯工程硕士生**，目前休学一年。",
        "focus": "我研究 **AI 安全、计算机视觉与视觉语言模型**。遇到模型出错时，我喜欢把它整理成别人也能复现的实验。打算投稿 ICCV 和 COLM 2027。",
        "featured": "作品", "code": "源代码", "all": "全部作品与在线演示 →",
        "notes": "研究方向与项目笔记",
        "research": "我好奇多模态模型如何推理、记住了什么，又会在什么情况下出错。研究也涵盖模型鲁棒性、内容完整性，以及如何让别人检查评估过程。",
        "results": "LumiGrid 结合亮度引导的曲线网格和 NAFNet，在 NTIRE 2025 留出测试图像上达到 24.57 dB，比原来的课程项目高出 8.1 dB。",
        "released": "我在 2026 年 9 月 28 日公开发布了 Taiwan Exam，10 月 5 日发布了 Zerostel。",
        "yuki": "想进一步了解我的作品，可以到 [niansia.com]({site}) 找 Yuki 聊聊。她用的模型就在你的浏览器里运行。",
        "tools": "工具与足迹",
        "city": "用我的 GitHub 贡献画成的台北。一栋楼是一个月，一扇窗是一天，白猫 Yuki 在屋顶间跳跃，灯一扇扇亮起。下方的地铁线路图是我用的工具：{tools}。",
        "key": "一栋楼是一个月，一扇窗是一天，有贡献的日子就会亮灯。101 的灯色跟真的一样，每天换一种；下面的地铁线是我常用的工具。这张图每天重画。",
        "contact": "联系与合作",
        "invite": "想一起读论文、复现实验，或设计一套评测吗？欢迎写信给我，我每封都会读喵。",
        "signal": "Yuki 和白猫站在写着 HI! 的积木底板上，一封信飞进信箱，爱心一颗颗冒出来。",
    },
}


def film(name: str, alt: str, width: str = "100%", narrow: str = "") -> str:
    """A looping AVIF for the page's theme, or its still for people who prefer no motion and for browsers without AVIF.

    `narrow` names the version for phones. On one line, because GitHub starts a new block at a line that begins with
    <source>, which would cut a link around it in two. See responsive() for the missing space in "scheme:dark".
    """
    def pair(base: str, ext: str) -> tuple[str, str]:
        return (f"{BRICKS}/{base}-dark.{ext}", f"{BRICKS}/{base}-light.{ext}") if ext == "avif" or narrow else (f"{BRICKS}/{base}.{ext}",) * 2
    out, sizes = [], ", ".join(NARROW)
    def add(media: str, src: str, kind: str = "") -> None:
        head = (f' type="{kind}"' if kind else "") + (f' media="{media}"' if media else "")
        out.append(f'<source{head} srcset="{src}">')
    if narrow:
        (nd, nl), (wd, wl) = pair(narrow, "webp"), pair(name, "webp")
        still = [(f"(prefers-reduced-motion: reduce) and {q}{d}", src) for d, src in ((" and (prefers-color-scheme:dark)", nd), ("", nl)) for q in NARROW]
        for media, src in still + [("(prefers-reduced-motion: reduce) and (prefers-color-scheme:dark)", wd), ("(prefers-reduced-motion: reduce)", wl)]:
            add(media, src)
        d, l = pair(narrow, "avif")
        add(", ".join(f"{q} and (prefers-color-scheme:dark)" for q in NARROW), d, "image/avif")
        add(sizes, l, "image/avif")
    else:
        add("(prefers-reduced-motion: reduce)", pair(name, "webp")[0])
    d, l = pair(name, "avif")
    add("(prefers-color-scheme: dark)", d, "image/avif")
    add("", l, "image/avif")
    sd, sl = pair(name, "webp")
    if sd != sl:
        add("(prefers-color-scheme: dark)", sd)
    return f'<picture>{"".join(out)}<img src="{sl}" width="{width}" alt="{escape(alt)}"></picture>'


def responsive(base: str, alt: str) -> str:
    """<base>-{light,dark}.svg, or <base>-narrow-{light,dark}.svg in a narrow column."""
    # For visitors who fixed GitHub to one theme, its <themed-picture> script turns
    # every source containing "prefers-color-scheme: dark" into always or never,
    # dropping any width condition. Written without the space, the phone source is
    # left alone; with it, desktops on the dark theme would get the phone picture.
    dark = ", ".join(f"{size} and (prefers-color-scheme:dark)" for size in NARROW)
    return f"""<picture>
  <source media="{dark}" srcset="{base}-narrow-dark.svg">
  <source media="{", ".join(NARROW)}" srcset="{base}-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="{base}-dark.svg">
  <img src="{base}-light.svg" width="100%" alt="{escape(alt)}">
</picture>"""


def menu(lang: str, suffix: str, code: str) -> str:
    # Only the picture's column has a width: with one on the text as well, phones shrink the picture to nothing.
    rows = []
    for p in PROJECTS:
        dest, repo = BASE + p["path"].format(lang=lang, suffix=suffix), f"https://github.com/{p['repo']}"
        rows.append(f"""<tr>
<td width="160"><a href="{dest}"><img src="assets/readme/projects/{p["id"]}.webp" width="160" alt="{p["name"]}"></a></td>
<td><a href="{dest}"><b>{p["name"]}</b></a> · <a href="{repo}">{code}</a><br>{escape(p[lang])}</td>
</tr>""")
    return "<table>\n" + "\n".join(rows) + "\n</table>"


def build(lang: str) -> str:
    c = T[lang]
    suffix = "" if lang == "en" else f"{lang.lower()}/"
    site = BASE + suffix
    hero = film("hero-wide", c["alt"], narrow="hero-narrow")
    urls = [f"{site}work/", f"{site}#research", f"{BASE}blog/{lang.lower()}/"]
    nav = " · ".join(f'<a href="{url}">{name}</a>' for name, url in zip(c["nav"], urls))
    languages = " · ".join(
        f"**{label}**" if key == lang else f"[{label}]({REPO}/{FILES[key]})"
        for key, label in LANGUAGES.items()
    )
    tools = (", " if lang == "en" else "、").join([stop for _, stops in LINES for stop in stops] + ["Git"])
    return f"""<div align="center">

<a href="{site}">{hero}</a>

<a href="{site}"><b>niansia.com</b></a> · {nav}

{languages}

</div>

{c["about"]}

{c["focus"]}

<details>
<summary>{c["notes"]}</summary>

{c["research"]}

{c["results"]}

{c["released"]}

{c["yuki"].format(site=site)}

</details>

## {c["featured"]}

{menu(lang, suffix, c["code"])}

<p align="right"><a href="{site}work/"><strong>{c["all"]}</strong></a></p>

## {c["tools"]}

{c["key"]}

{responsive(CITY, c["city"].format(tools=tools))}

## {c["contact"]}

{c["invite"]}

**[{EMAIL}](mailto:{EMAIL})** &nbsp; `(=^･ω･^=)`

<a href="mailto:{EMAIL}">{film("contact", c["signal"])}</a>
"""


if __name__ == "__main__":
    for lang, name in FILES.items():
        (ROOT / name).write_text(build(lang), encoding="utf-8", newline="\n")
        print("wrote", name)
