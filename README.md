# Python 桌面工具箱

基于 CustomTkinter 与 Tkinter 构建的 Windows 桌面工具集合，由统一启动器统一管理各个独立工具模块。

[![License](https://img.shields.io/badge/license-GPL--3.0-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-lightgrey.svg)]()
[![Python](https://img.shields.io/badge/python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Version](https://img.shields.io/badge/version-1.0.0-success.svg)](CHANGELOG.md)

![启动器界面](docs/screenshots/launcher.png)

---

## 目录

- [功能概览](#功能概览)
- [环境要求](#环境要求)
- [安装与运行](#安装与运行)
- [工具说明](#工具说明)
- [打包发布](#打包发布)
- [项目结构](#项目结构)
- [已知限制](#已知限制)
- [贡献指南](#贡献指南)
- [许可证](#许可证)

---

## 功能概览

| 模块 | 核心能力 |
| :--- | :--- |
| **智能裁剪工具** | 倍数裁剪、高精度圆形头像生成、图片叠加与文字水印，支持可视化拖拽定位 |
| **二维码 / 条码工具** | 生成二维码与 13 种一维码，支持纠错等级配置、中心 Logo 嵌入；图片反向识别 |
| **图片格式转换** | 批量转换 AVIF、PNG、JPG、WEBP、TIFF 等格式，支持目录递归处理 |
| **系统截图工具** | 参照 Windows 11 原生截图交互的区域框选截图，结果直接写入剪贴板 |

所有模块均可在启动器中一键拉起，也可脱离启动器单独运行。

---

## 环境要求

| 项目 | 要求 |
| :--- | :--- |
| 操作系统 | Windows 10 / 11 |
| Python | 3.9 及以上 |
| 依赖管理 | pip |

> 项目使用 `ctypes.windll`、`winreg`、`subprocess explorer` 等 Windows 专属 API，暂不支持跨平台运行。

---

## 安装与运行

### 1. 克隆仓库

```bash
git clone https://github.com/MEIMAOA/python-toolbox.git
cd python-toolbox
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

> **关于 pyzbar**：Windows 环境下 `pyzbar` 通常随包附带 zbar 动态库。若条码识别时报
> `Unable to find zbar shared library`，请从
> [pyzbar releases](https://github.com/NaturalHistoryMuseum/pyzbar/releases)
> 下载 `libzbar-64.dll`，放置于 `C:\Windows\System32\` 或 Python 安装目录下。

### 3. 启动

```bash
python launcher.py
```

启动器按以下优先级查找工具入口：

1. `dist/<工具名>.exe`（打包后的可执行文件）
2. `tools/<工具名>.py`（源码文件）

### 4. 单独运行模块

```bash
python tools/crop_gui.py
python tools/qr_tool.py
python tools/format_converter.py
python tools/native_snip.py
```

---

## 工具说明

### 智能裁剪工具 `tools/crop_gui.py`

面向头像、图标、封面图等场景的批量图像预处理工具。

- **倍数裁剪**：将图像宽高裁剪至能被指定数值整除，支持左 / 中 / 右、上 / 中 / 下对齐
- **圆形裁剪**：自动居中裁切为正方形，并应用 10×10 超采样抗锯齿圆形遮罩
- **图片叠加**：支持底图 + 叠加图合成，提供预设位置（四角、居中、Windows 锁屏）与拖拽定位
- **文字水印**：使用微软雅黑渲染多行文字，支持字号、颜色、位置调节

### 二维码 / 条码工具 `tools/qr_tool.py`

统一的编码生成与识别入口。

- **二维码生成**：纠错等级可选 L / M / Q / H，支持嵌入中心 Logo 图片
- **一维码生成**：支持 CODE39、CODE128、CODABAR、ITF、EAN8、EAN13、EAN14、UPCA、ISBN13、ISSN
- **样式定制**：自定义前景色、背景色、输出尺寸
- **反向识别**：从图片中解码二维码或一维码，单张图片可同时识别多个条码

### 图片格式转换 `tools/format_converter.py`

面向批量图片格式统一的转换工具。

- **输入格式**：PNG、JPG、BMP、WEBP、TIFF、AVIF
- **输出格式**：PNG、JPG、BMP、WEBP、TIFF
- **批量模式**：支持逐文件选择或整目录递归导入
- AVIF 支持依赖 `pillow-avif-plugin`

### 系统截图工具 `tools/native_snip.py`

参照 Windows 11 原生截图交互的区域选取工具。

- 框选屏幕区域后自动写入剪贴板
- 保持与系统截图一致的操作习惯

---

## 打包发布

### 安装开发依赖

```bash
pip install -r requirements-dev.txt
```

### 一键打包

```bash
python build.py
```

`build.py` 将依次调用 PyInstaller，为每个工具生成独立的单文件 exe，产物统一输出至 `dist/` 目录。

### 发布到 GitHub Releases

1. 运行 `python build.py` 生成全部 exe
2. 进入仓库 Releases 页面，创建新版本（如 `v1.0.0`）
3. 上传 `dist/` 下的全部可执行文件
4. 发布

详细说明见 [docs/BUILD.md](docs/BUILD.md)。

---

## 项目结构

```
python-toolbox/
├── launcher.py                # 统一启动器
├── build.py                   # 一键打包脚本
├── requirements.txt           # 运行时依赖
├── requirements-dev.txt       # 开发 / 打包依赖
├── tools/
│   ├── crop_gui.py            # 智能裁剪工具
│   ├── qr_tool.py             # 二维码 / 条码工具
│   ├── format_converter.py    # 图片格式转换
│   └── native_snip.py         # 系统截图工具
├── docs/
│   ├── screenshots/           # 截图资源
│   └── BUILD.md               # 打包说明
├── .github/
│   └── ISSUE_TEMPLATE/        # Issue 模板
├── LICENSE                    # GPL-3.0
├── CHANGELOG.md               # 版本记录
└── README.md
```

---

## 已知限制

- 仅支持 Windows 平台，跨平台运行需自行适配 `winreg`、`ctypes.windll` 等调用
- 各工具在首次运行时会在当前工作目录生成 `*_settings.json`，用于保存窗口位置与尺寸；该类文件已在 `.gitignore` 中排除
- 依赖 `pyzbar` 的条码识别功能在部分环境需手动配置 zbar 动态库，参见 [安装与运行](#安装与运行)

---

## 贡献指南

欢迎通过 Issue 与 Pull Request 参与改进。

1. Fork 本仓库
2. 创建特性分支 `git checkout -b feature/<名称>`
3. 提交修改 `git commit -m "feat: <简要描述>"`
4. 推送分支 `git push origin feature/<名称>`
5. 提交 Pull Request

提交信息遵循 [Conventional Commits](https://www.conventionalcommits.org/zh-hans/) 规范。

---

## 许可证

本项目基于 [GNU General Public License v3.0](LICENSE) 发布。

| 权限 | 说明 |
| :--- | :--- |
| 使用 | 允许，包括商业用途 |
| 修改 | 允许 |
| 分发 | 允许，需附带完整源代码 |
| 衍生作品 | 必须以 **GPL-3.0** 协议开源 |
| 版权声明 | 必须保留原作者版权信息 |

完整条款见 [LICENSE](LICENSE) 或 <https://www.gnu.org/licenses/gpl-3.0.html>。
