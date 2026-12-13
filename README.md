# 福建高考数学真题 · 大题逐题讲解（2010–2026 理科）

面向基础薄弱的同学：每道大题都回到课本公式，讲清“为什么”，再一步一步算。整个项目由 Claude（Claude Code）完成：整理题目、写讲义、画图、写讲解脚本、合成配音和字幕、生成视频。

**在线浏览（按试卷 / 按考点查题，直接播放讲解视频）：https://oliver19880910.github.io/fujian-gaokao-math/**

- 共 17 套试卷、80 多道大题，绝大多数配有讲解视频
- 讲解视频：[`output/videos/`](output/videos/)（每题一个 mp4，附 srt 字幕），可直接下载
- 讲义（Markdown）：[`site/README.md`](site/README.md)，按试卷和按考点两种目录
- 调研与设计文档：[`docs/`](docs/)
- 题目与讲解数据：[`kb/`](kb/)；生成脚本：[`tools/`](tools/)

## 说明

- 配音由 AI 合成，讲解内容由 AI 生成。如果发现讲错的地方，欢迎提 Issue 指出。
- 视频文件名规则：`年份-卷别-题号.mp4`，例如 `2025-g1-19.mp4` 是 2025 全国一卷第 19 题。

## 自己生成

```bash
python3 -m venv .venv && .venv/bin/pip install imageio-ffmpeg pillow matplotlib numpy edge-tts pyyaml

# 生成某道题的视频（默认微软神经网络中文语音，需联网；--tts say 用 macOS 本地语音离线生成）
.venv/bin/python tools/render_video.py kb/papers/2024-新高考I卷/q01.yaml

# 生成讲义和网页
.venv/bin/python tools/build_kb.py
```

不依赖 LaTeX 和 Manim：公式用 matplotlib 渲染，视频用自带 ffmpeg 合成。
