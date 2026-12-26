<div align="center">

<a href="https://niansia.com/zh-cn/"><picture>
  <source media="(max-width: 560px) and (prefers-color-scheme:dark), (min-width: 768px) and (max-width: 900px) and (prefers-color-scheme:dark)" srcset="assets/readme/hero/hero-zh-CN-narrow-dark.svg">
  <source media="(max-width: 560px), (min-width: 768px) and (max-width: 900px)" srcset="assets/readme/hero/hero-zh-CN-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/hero/hero-zh-CN-dark.svg">
  <img src="assets/readme/hero/hero-zh-CN-light.svg" width="100%" alt="Niansia · AI 安全与计算机视觉。Yuki 坐在能看见台北 101 的书桌旁，目标检测模型给画面贴上标签；加上极淡的扰动后，同一张图的标签全变了：笔记本电脑成了披萨，Yuki 成了猫。">
</picture></a>

<sub>标签都是真的：同一个 Faster R-CNN 看了这张图两次，第二次加了噪声，0 到 255 的色值，每个最多只差 2。<a href="https://github.com/niansia/niansia/blob/main/tools/attack_hero.py">看看怎么骗的</a></sub>

<a href="https://niansia.com/zh-cn/"><b>niansia.com</b></a> · <a href="https://niansia.com/zh-cn/work/">作品集</a> · <a href="https://niansia.com/zh-cn/#research">研究</a> · <a href="https://niansia.com/blog/zh-cn/">博客</a>

[繁體中文](https://github.com/niansia/niansia/blob/main/README.zh-TW.md) · **简体中文** · [English](https://github.com/niansia/niansia/blob/main/README.md)

</div>

我是 **Niansia**，毕业于**元智大学资讯工程学系**，现为**阳明交通大学资讯工程硕士生**，目前休学一年。

我研究 **AI 安全、计算机视觉与视觉语言模型**。遇到模型出错时，我喜欢把它整理成别人也能复现的实验。最近在准备投稿 CVPR、ICCV 和 COLM 2027。

<details>
<summary>研究方向与项目笔记</summary>

我好奇多模态模型如何推理、记住了什么，又会在什么情况下出错。研究也涵盖模型鲁棒性、内容完整性，以及如何让别人检查评估过程。

LumiGrid 结合亮度引导的曲线网格和 NAFNet，在 NTIRE 2025 留出测试图像上达到 24.57 dB，比原来的课程项目高出 8.1 dB。

我在 2026 年 9 月 28 日公开发布了 Taiwan Exam，10 月 5 日发布了 Zerostel。

想进一步了解我的作品，可以到 [niansia.com](https://niansia.com/zh-cn/) 找 Yuki 聊聊。她用的模型就在你的浏览器里运行。

</details>

## 精选作品

<div>
  <a href="https://niansia.com/p/zerostel/zh-cn/"><picture>
    <source media="(max-width: 960px)" srcset="assets/readme/covers/zerostel-portrait.webp">
    <img align="left" width="40%" src="assets/readme/covers/zerostel.webp" alt="Zerostel · 看看如何恢复">
  </picture></a>
  <h3><a href="https://github.com/zerostel/zerostel">Zerostel</a></h3>
  <p>记录 AI 对代码的修改，改错了就用一条命令恢复。</p>
  <p><a href="https://niansia.com/p/zerostel/zh-cn/">看看如何恢复 →</a></p>
  <br clear="both">
</div>
<div>
  <a href="https://niansia.com/lab/lumigrid/?lang=zh-CN"><picture>
    <source media="(max-width: 960px)" srcset="assets/readme/covers/lumigrid-portrait.webp">
    <img align="left" width="40%" src="assets/readme/covers/lumigrid.webp" alt="LumiGrid · 对比处理效果">
  </picture></a>
  <h3><a href="https://github.com/niansia/LumiGrid">LumiGrid</a></h3>
  <p>找回夜景暗处的细节。拖动分隔线，对比原图和提亮后的图像。</p>
  <p><a href="https://niansia.com/lab/lumigrid/?lang=zh-CN">对比处理效果 →</a></p>
  <br clear="both">
</div>
<div>
  <a href="https://niansia.com/exams/zh-cn/"><picture>
    <source media="(max-width: 960px)" srcset="assets/readme/covers/taiwan-exam-portrait.webp">
    <img align="left" width="40%" src="assets/readme/covers/taiwan-exam.webp" alt="Taiwan Exam · 浏览模拟试题">
  </picture></a>
  <h3><a href="https://github.com/niansia/taiwan-exam">Taiwan Exam</a></h3>
  <p>让 AI 出学测模拟卷，遮住答案重做一遍，再生成试卷和详解。</p>
  <p><a href="https://niansia.com/exams/zh-cn/">浏览模拟试题 →</a></p>
  <br clear="both">
</div>

### 其他实验

- **[Adversarial Lab](https://github.com/niansia/adversarial-lab)** · 在浏览器里对比普通模型与对抗训练模型的预测。 [在线体验 ↗](https://niansia.com/lab/adversarial/?lang=zh-CN)
- **[ChromaRecover](https://github.com/niansia/ChromaRecover)** · 在本地找出藏在细微色差里的形状。 [在线体验 ↗](https://niansia.com/lab/chromarecover/?lang=zh-CN)
- **[KCrashLab](https://github.com/niansia/KCrashLab)** · 模拟 Windows 驱动故障，让每次实验的结果都能独立验证。

<p align="right"><a href="https://niansia.com/zh-cn/work/"><strong>全部作品与在线演示 →</strong></a></p>

## 工具与足迹

一栋楼是一个月，一扇窗是一天，有贡献的日子就会亮灯。101 的灯色跟真的一样，每天换一种；下面的地铁线是我常用的工具。这张图每天重画。

<picture>
  <source media="(max-width: 560px) and (prefers-color-scheme:dark), (min-width: 768px) and (max-width: 900px) and (prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/niansia/niansia/output/taipei-narrow-dark.svg">
  <source media="(max-width: 560px), (min-width: 768px) and (max-width: 900px)" srcset="https://raw.githubusercontent.com/niansia/niansia/output/taipei-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/niansia/niansia/output/taipei-dark.svg">
  <img src="https://raw.githubusercontent.com/niansia/niansia/output/taipei-light.svg" width="100%" alt="用我的 GitHub 贡献画成的台北。一栋楼是一个月，一扇窗是一天，白猫 Yuki 在屋顶间跳跃，灯一扇扇亮起。下方的地铁线路图是我用的工具：Python、PyTorch、OpenCV、scikit-learn、TypeScript、React、Node.js、SQLite、C#、.NET、Git。">
</picture>

## 联系与合作

想一起读论文、复现实验，或设计一套评测吗？欢迎写信给我，我每封都会读喵。

**[niansia930202@gmail.com](mailto:niansia930202@gmail.com)** &nbsp; `(=^･ω･^=)`

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/readme/contact-terminal-dark.svg"><img src="assets/readme/contact-terminal-light.svg" width="100%" alt="终端发出邮件，Yuki 收到新消息后冒出爱心。"></picture>
