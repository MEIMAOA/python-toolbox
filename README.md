\# Python 桌面工具箱



一个基于 \*\*CustomTkinter + Tkinter\*\* 的 Windows 桌面小工具集合，所有工具由一个统一的启动器管理。



\[!\[License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)

!\[Platform](https://img.shields.io/badge/platform-Windows-lightgrey)

!\[Python](https://img.shields.io/badge/python-3.9%2B-blue)



!\[启动器截图](docs/screenshots/launcher.png)



\## ✨ 功能一览



| 工具 | 说明 |

|------|------|

| 🖼 \*\*智能裁剪工具\*\* | 倍数裁剪、高精度圆形头像（10×10 超采样抗锯齿）、图片叠加、可拖动文字水印 |

| 🔗 \*\*二维码 / 条码工具\*\* | 生成二维码（支持 L/M/Q/H 纠错等级、中心 Logo）、13 种一维码；从图片识别二维码/条码 |

| 🔄 \*\*图片格式转换\*\* | 批量转换 AVIF / PNG / JPG / WEBP / TIFF，支持整个文件夹递归处理 |

| 🟩 \*\*Minecraft 地图画\*\* | 自动根据图片尺寸决定地图画大小，导出 `.dat` / 结构 JSON / 命令列表 / 预览图 |



\## 📦 安装



\### 环境要求

\- \*\*Windows 10 / 11\*\*（项目使用 `ctypes.windll`、`winreg` 等 Windows 专属 API）

\- Python \*\*3.9+\*\*



\### 安装依赖



```bash

git clone https://github.com/<你的用户名>/python-toolbox.git

cd python-toolbox

pip install -r requirements.txt

```



> `pyzbar` 在 Windows 上通常自带 zbar DLL；若识别时报 `Unable to find zbar shared library`，

> 请从 \[pyzbar releases](https://github.com/NaturalHistoryMuseum/pyzbar/releases) 下载 `libzbar-64.dll`，

> 放到 `C:\\Windows\\System32\\` 或 Python 安装目录下。



\## 🚀 运行



```bash

python launcher.py

```



启动器会优先查找 `dist/<工具名>.exe`，找不到则回退到 `tools/<工具名>.py` 直接运行源码。



\### 单独运行某个工具



```bash

python tools/crop\_gui.py

python tools/qr\_tool.py

python tools/format\_converter.py

python tools/mapart\_gui.py

```



\## 🛠 各工具详解



\### 智能裁剪工具（`tools/crop\_gui.py`）

\- \*\*倍数裁剪\*\*：将图片宽高裁剪到能被指定倍数整除，可选择对齐方式

\- \*\*圆形裁剪\*\*：自动居中裁剪为正方形并应用圆形遮罩，10×10 超采样抗锯齿

\- \*\*图片叠加 + 文字水印\*\*：可视化预览，可拖动定位；支持预设位置（右下角 / Windows 锁屏 等）



\### 二维码 / 条码工具（`tools/qr\_tool.py`）

\- 支持二维码（可调纠错等级 L/M/Q/H，可嵌入中心 Logo）

\- 支持一维码：CODE39 / CODE128 / CODABAR / ITF / EAN8 / EAN13 / EAN14 / UPCA / ISBN13 / ISSN 等

\- 自定义前景色、背景色、尺寸

\- 图片识别模式：一张图内可识别多个码



\### 图片格式转换（`tools/format\_converter.py`）

\- 批量选择文件或整个文件夹

\- 目标格式：PNG / JPG / BMP / WEBP / TIFF

\- 依赖 `pillow-avif-plugin` 支持 AVIF 输入



\### Minecraft 地图画生成器（`tools/mapart\_gui.py`）

\- 地图尺寸由图片分辨率\*\*自动决定\*\*（长边 ≤ 512）

\- 支持\*\*立体 / 平板 / 纯地图数据\*\*三种模式

\- 导出 4 种文件：

&#x20; - `.dat` — 地图数据

&#x20; - `\_结构.json` — 方块结构

&#x20; - `\_命令.txt` — 逐方块 `setblock` 命令

&#x20; - `\_预览.png` — 结果预览



\## 🔧 打包



```bash

pip install -r requirements-dev.txt

python build.py

```



产物在 `dist/` 目录，每个工具一个独立 exe。详见 \[docs/BUILD.md](docs/BUILD.md)。



\## 📁 项目结构



```

python-toolbox/

├── launcher.py                # 主启动器

├── build.py                   # 批量打包脚本

├── requirements.txt

├── requirements-dev.txt

├── tools/

│   ├── crop\_gui.py

│   ├── qr\_tool.py

│   ├── format\_converter.py

│   └── mapart\_gui.py

├── docs/

│   ├── screenshots/

│   └── BUILD.md

├── .github/

│   └── ISSUE\_TEMPLATE/

├── LICENSE

├── CHANGELOG.md

└── README.md

```



\## ⚠️ 已知限制



\- 仅支持 Windows（依赖 `winreg` / `ctypes.windll` / `subprocess explorer` 等）

\- `mapart\_gui.py` 使用 `ttkbootstrap` 主题库，视觉风格与其它 `customtkinter` 工具不同

\- 各工具首次运行会在\*\*当前工作目录\*\*生成 `\*\_settings.json` 记录窗口位置，已在 `.gitignore` 中排除



\## 🤝 贡献



欢迎 PR 与 Issue！



1\. Fork 本仓库

2\. 新建分支 `git checkout -b feature/xxx`

3\. 提交改动 `git commit -m "feat: xxx"`

4\. 推送 `git push origin feature/xxx`

5\. 发起 Pull Request



提交请遵循 \[Conventional Commits](https://www.conventionalcommits.org/zh-hans/)。



\## 📄 许可证



本项目基于 \[GNU General Public License v3.0](LICENSE) 开源。



\- ✅ 可自由使用、修改、商用、分发

\- 📌 衍生作品必须以 \*\*GPLv3\*\* 开源

\- 📌 分发时必须附带完整源代码或获取方式

\- 📌 必须保留原作者版权声明



详见 \[LICENSE](LICENSE) 或 <https://www.gnu.org/licenses/gpl-3.0.html>。

