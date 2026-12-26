"""Generate all profile READMEs with python tools/build_readmes.py.

The banner is tools/render_hero.py, with labels from tools/attack_hero.py. The daily "Taipei by
contributions" animation is tools/render_city.py and the contact terminal is
tools/render_yuki_svgs.py.
"""

from __future__ import annotations

import re
from html import escape
from pathlib import Path

from render_city import LINES

ROOT = Path(__file__).resolve().parents[1]
EMAIL = "niansia930202@gmail.com"
REPO = "https://github.com/niansia/niansia/blob/main"
CODE = f"{REPO}/tools/attack_hero.py"
CITY = "https://raw.githubusercontent.com/niansia/niansia/output/taipei"
# Where GitHub's text column is too narrow for the desktop picture: phones, and
# tablets that already show the profile sidebar.
NARROW = ("(max-width: 560px)", "(min-width: 768px) and (max-width: 900px)")
FILES = {"en": "README.md", "zh-TW": "README.zh-TW.md", "zh-CN": "README.zh-CN.md"}
LANGUAGES = {"zh-TW": "繁體中文", "zh-CN": "简体中文", "en": "English"}
BASE = "https://niansia.com/"

# Keep the same order as the desk on niansia.com. The cover opens the project
# or demo. The title always goes directly to the source repository.
FEATURED = [
    {
        "id": "zerostel", "name": "Zerostel", "repo": "zerostel/zerostel",
        "path": "p/zerostel/{suffix}",
        "en": ("Track an AI coding agent’s edits and undo a change with one command.", "See how it works"),
        "zh-TW": ("記錄 AI 改過的程式碼，改壞了就用一行指令復原。", "看看如何復原"),
        "zh-CN": ("记录 AI 对代码的修改，改错了就用一条命令恢复。", "看看如何恢复"),
    },
    {
        "id": "lumigrid", "name": "LumiGrid", "repo": "niansia/LumiGrid",
        "path": "lab/lumigrid/?lang={lang}",
        "en": ("Recover detail in low-light photos right in your browser.", "Compare photos"),
        "zh-TW": ("找回夜景暗處的細節。拖曳分隔線，比較原圖和增亮後的影像。", "比較前後差異"),
        "zh-CN": ("找回夜景暗处的细节。拖动分隔线，对比原图和提亮后的图像。", "对比处理效果"),
    },
    {
        "id": "taiwan-exam", "name": "Taiwan Exam", "repo": "niansia/taiwan-exam",
        "path": "exams/{suffix}",
        "en": ("Generate a mock GSAT for Taiwan with a separate PDF of worked solutions.", "Browse exams"),
        "zh-TW": ("讓 AI 出學測模擬考，遮住答案重解一遍，再輸出題本和詳解。", "瀏覽模擬試題"),
        "zh-CN": ("让 AI 出学测模拟卷，遮住答案重做一遍，再生成试卷和详解。", "浏览模拟试题"),
    },
]

MORE = [
    {"name": "Adversarial Lab", "repo": "adversarial-lab", "demo": "adversarial",
     "en": "See how adversarial training changes a classifier’s predictions.",
     "zh-TW": "在瀏覽器裡比較一般模型與對抗訓練模型的判斷。", "zh-CN": "在浏览器里对比普通模型与对抗训练模型的预测。"},
    {"name": "ChromaRecover", "repo": "ChromaRecover", "demo": "chromarecover",
     "en": "Reveal shapes hidden in subtle color differences, locally.",
     "zh-TW": "在自己的裝置上，找出藏在細微色差裡的形狀。", "zh-CN": "在本地找出藏在细微色差里的形状。"},
    {"name": "KCrashLab", "repo": "KCrashLab",
     "en": "Simulate Windows driver failures and check the evidence from each run.",
     "zh-TW": "模擬 Windows 驅動程式故障，讓每次實驗的結果都能獨立驗證。", "zh-CN": "模拟 Windows 驱动故障，让每次实验的结果都能独立验证。"},
]

T = {
    "en": {
        "alt": "Niansia · AI security and computer vision. Yuki sits at her desk above Taipei while a detector labels the scene. After a faint perturbation the same picture gets different labels: the laptop becomes a pizza and Yuki a cat.",
        "real": "These labels are real. A Faster R-CNN read this picture twice, the second time with noise that changes no color value by more than 2 out of 255. [See the attack]({code})",
        "nav": ["Projects", "Research", "Blog"],
        "about": "I’m **Niansia**, a computer science master’s student at **NYCU** in Taiwan, currently on a one-year leave. I studied computer science at **Yuan Ze University**.",
        "focus": "I study **AI security, computer vision and vision-language models**. I like to turn model failures into experiments other people can reproduce. I’m preparing submissions for CVPR, ICCV and COLM 2027.",
        "more": "More experiments", "featured": "Featured projects", "demo": "Try it", "all": "All projects and demos →",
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
        "signal": "Yuki celebrates a new message at the terminal.",
    },
    "zh-TW": {
        "alt": "Niansia · AI 安全與電腦視覺。Yuki 坐在能看見台北 101 的書桌旁，物件偵測模型替畫面貼上標籤；加上極淡的擾動後，同一張圖的標籤全變了：筆電成了披薩，Yuki 成了貓。",
        "real": "標籤都是真的：同一個 Faster R-CNN 看了這張圖兩次，第二次加了雜訊，0 到 255 的色值，每個最多只差 2。[看看怎麼騙的]({code})",
        "nav": ["作品集", "研究", "部落格"],
        "about": "我是 **Niansia**，畢業於**元智大學資訊工程學系**，現為**陽明交通大學資訊工程碩士生**，目前休學一年。",
        "focus": "我研究 **AI 安全、電腦視覺與視覺語言模型**。遇到模型出錯時，我喜歡把它整理成別人也能重現的實驗。最近在準備投稿 CVPR、ICCV 和 COLM 2027。",
        "more": "其他實驗", "featured": "精選作品", "demo": "動手試試", "all": "全部作品與互動展示 →",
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
        "signal": "終端機送出信件，Yuki 收到新訊息後冒出愛心。",
    },
    "zh-CN": {
        "alt": "Niansia · AI 安全与计算机视觉。Yuki 坐在能看见台北 101 的书桌旁，目标检测模型给画面贴上标签；加上极淡的扰动后，同一张图的标签全变了：笔记本电脑成了披萨，Yuki 成了猫。",
        "real": "标签都是真的：同一个 Faster R-CNN 看了这张图两次，第二次加了噪声，0 到 255 的色值，每个最多只差 2。[看看怎么骗的]({code})",
        "nav": ["作品集", "研究", "博客"],
        "about": "我是 **Niansia**，毕业于**元智大学资讯工程学系**，现为**阳明交通大学资讯工程硕士生**，目前休学一年。",
        "focus": "我研究 **AI 安全、计算机视觉与视觉语言模型**。遇到模型出错时，我喜欢把它整理成别人也能复现的实验。最近在准备投稿 CVPR、ICCV 和 COLM 2027。",
        "more": "其他实验", "featured": "精选作品", "demo": "在线体验", "all": "全部作品与在线演示 →",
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
        "signal": "终端发出邮件，Yuki 收到新消息后冒出爱心。",
    },
}


def picture(light: str, dark: str, alt: str) -> str:
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{dark}">'
            f'<img src="{light}" width="100%" alt="{escape(alt)}"></picture>')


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


def link(s: str) -> str:
    """The one Markdown link of a sentence as HTML, for use inside HTML tags."""
    return re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', s)


def project_row(project: dict, lang: str, suffix: str) -> str:
    pitch, label = project[lang]
    dest = BASE + project["path"].format(lang=lang, suffix=suffix)
    cover = f"assets/readme/covers/{project['id']}"
    return f"""<div>
  <a href="{dest}"><picture>
    <source media="(max-width: 960px)" srcset="{cover}-portrait.webp">
    <img align="left" width="40%" src="{cover}.webp" alt="{project['name']} · {escape(label)}">
  </picture></a>
  <h3><a href="https://github.com/{project['repo']}">{project['name']}</a></h3>
  <p>{escape(pitch)}</p>
  <p><a href="{dest}">{escape(label)} →</a></p>
  <br clear="both">
</div>"""


def build(lang: str) -> str:
    c = T[lang]
    suffix = "" if lang == "en" else f"{lang.lower()}/"
    site = BASE + suffix
    # On one line: GitHub starts a new block at a line that begins with <source>, which would cut the link in two.
    hero = responsive(f"assets/readme/hero/hero-{lang}", c["alt"]).replace("\n", "").replace("  <", "<")
    urls = [f"{site}work/", f"{site}#research", f"{BASE}blog/{lang.lower()}/"]
    nav = " · ".join(f'<a href="{url}">{name}</a>' for name, url in zip(c["nav"], urls))
    languages = " · ".join(
        f"**{label}**" if key == lang else f"[{label}]({REPO}/{FILES[key]})"
        for key, label in LANGUAGES.items()
    )
    featured = "\n".join(project_row(project, lang, suffix) for project in FEATURED)
    more = []
    for project in MORE:
        line = f"- **[{project['name']}](https://github.com/niansia/{project['repo']})** · {project[lang]}"
        if "demo" in project:
            line += f" [{c['demo']} ↗]({BASE}lab/{project['demo']}/?lang={lang})"
        more.append(line)
    links = "\n".join(more)
    tools = (", " if lang == "en" else "、").join([stop for _, stops in LINES for stop in stops] + ["Git"])
    return f"""<div align="center">

<a href="{site}">{hero}</a>

<sub>{link(c["real"].format(code=CODE))}</sub>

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

{featured}

### {c["more"]}

{links}

<p align="right"><a href="{site}work/"><strong>{c["all"]}</strong></a></p>

## {c["tools"]}

{c["key"]}

{responsive(CITY, c["city"].format(tools=tools))}

## {c["contact"]}

{c["invite"]}

**[{EMAIL}](mailto:{EMAIL})** &nbsp; `(=^･ω･^=)`

{picture("assets/readme/contact-terminal-light.svg", "assets/readme/contact-terminal-dark.svg", c["signal"])}
"""


if __name__ == "__main__":
    for lang, name in FILES.items():
        (ROOT / name).write_text(build(lang), encoding="utf-8", newline="\n")
        print("wrote", name)
