# TicketGL

**用 Python 编排二维动效，用 OpenGL 合成每一帧。**

A frame-addressable 2D compositor for Python, ModernGL and FFmpeg.

[English](README.en.md) · [下载与示例](https://github.com/freeznight/ticketgl/releases/latest) · [时间线格式](docs/format.md) · [MIT](LICENSE)

![《多出的 48 张票》片段，先揭开三张票的批次号，再标出重复的 B07](docs/tickets.gif)

TicketGL 从一个真实的制作问题中拆了出来。做 18 秒的票务动画时，我想直接跳到第 285 帧检查盖章位置，改完一个标题也只重出对应的四秒。于是把每一帧描述成一组按绘制顺序排列的图层，让渲染器可以独立重放任意一帧。

仓库自带《多出的 48 张票》的横版和竖版。票务数据是模拟的，文字已经绘入 PNG。下载后无需配置中文字体、浏览器、Node.js 或云服务。

## 第一次运行

需要 Python 3.10 以上、支持 OpenGL 3.3 的驱动，以及可从 PATH 调用且包含 libx264 的 FFmpeg。建议使用独立 Python 环境。

```sh
git clone https://github.com/freeznight/ticketgl.git
cd ticketgl
python -m pip install .
python -m ticketgl doctor
python -m ticketgl render examples/tickets/main.json renders/tickets.mp4
```

在已经解压的源码目录中，可以跳过前两行。只安装 wheel 会得到渲染器，示例工程另附在源码包中。运行前用 `ffmpeg -encoders` 检查本机是否提供 libx264。

| 要做的事 | 命令 |
| --- | --- |
| 检查分镜和素材尺寸 | `ticketgl check examples/tickets/main.json` |
| 导出单帧 | `ticketgl still examples/tickets/main.json renders/check.png --frame 285` |
| 只重出 120 帧 | `ticketgl render examples/tickets/main.json renders/patch.mp4 --start 351 --end 471` |
| 生成竖屏版 | `ticketgl render examples/tickets/portrait.json renders/vertical.mp4` |
| 加自己的配乐 | `ticketgl render examples/tickets/main.json renders/scored.mp4 --audio music.wav` |

帧号从 0 开始，结束帧不包括在内。渲染部分区间时，音频从完整时间线的对应位置开始。默认保留已有文件，明确需要替换时加 `--overwrite`。

## 从自己的画面开始

[examples/hello.py](examples/hello.py) 用 Pillow 画三个透明图层。改动半径、相位或旋转角后，重新生成 JSON 并渲染。

```sh
python examples/hello.py
python -m ticketgl render renders/hello/hello.json renders/hello.mp4
```

[票务分镜源码](examples/tickets/make_timeline.py) 负责入场、翻开编号、盖章、退场和横竖屏重排。在仓库根目录执行 `python examples/tickets/make_timeline.py` 会重建两个示例 JSON。替换数值或文案时也要替换带有原文字的美术图层。

```python
from ticketgl import Project, Renderer, render

project = Project.load("examples/tickets/main.json")
with Renderer(project) as scene:
    scene.image(285).save("stamp.png")
render(project, "clip.mp4", start=351, end=471)
```

## 4.44 秒是怎样测出来的

最初的本地实验在 Windows、RTX 4060 上，把 540 帧 1920×1080 图层动画合成为 18 秒、30 fps 的 H.264 视频。两次独立输出分别用时 **4.435 秒和 4.107 秒**。两轮之间调整过字幕和转场，计时从渲染进程启动到进程退出。显卡负责纹理混合，CPU 通过 FFmpeg 的 libx264 编码，参数为 veryfast、CRF 16、4 线程。

这个时间只覆盖载入、合成和视频编码。脚本创作、美术图层生成、配音和混音均已在此前完成。性能随硬件、图层数、分辨率和编码设置变化。

**v0.1.0 安装包复测**　同一台电脑，使用 Python 3.12、ModernGL 5.13.0、Pillow 13.0.0 和 FFmpeg 7.1，连续启动三个独立进程渲染同一份横版示例。实测 5.118、5.251、5.121 秒，中位数 5.121 秒（105.4 帧/秒）。用 [benchmark.py](benchmark.py) 可以在自己的电脑上复测。

```sh
python benchmark.py
python -m unittest discover -s tests -v
```

## 实现边界

- PNG 或 JPEG 只上传到本机 OpenGL 上下文一次，透明像素预乘后生成多级纹理。每帧按给定的位置、缩放、旋转和透明度绘制。
- 输出为不透明的 MP4 或 PNG。视频编码使用 8 位 YUV 4:2:0，画布宽高须为偶数。全部图层驻留显存，超大素材应先缩放。
- 支持一条可选的本地音轨。排版、补间、复杂三维场景和多轨混音由上层制作工具完成。
- 已实测 Windows 上的 NVIDIA 显卡。无显示器的 Linux 环境会尝试 EGL，其他平台和驱动组合仍需验证。可用 `ticketgl doctor --backend egl` 检查。
- 仅使用可信项目与媒体。发布包不包含第三方依赖、FFmpeg、字体文件或合成声线。第三方工具各自遵循其许可。

代码与仓库内原创示例采用 [MIT 许可](LICENSE)。
