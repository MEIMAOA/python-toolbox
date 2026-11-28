"""
一键打包所有工具为独立 exe（使用 PyInstaller）
使用方法：
    pip install -r requirements-dev.txt
    python build.py
产物统一输出到 dist/ 目录
"""

import os
import sys
import subprocess

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DIST_DIR = os.path.join(BASE_DIR, "dist")
BUILD_DIR = os.path.join(BASE_DIR, "build")

# (exe 名称, 脚本相对路径)
TOOLS = [
    ("launcher",        "launcher.py"),
    ("crop_gui",        "tools/crop_gui.py"),
    ("qr_tool",         "tools/qr_tool.py"),
    ("format_converter", "tools/format_converter.py"),
    ("mapart_gui",      "tools/mapart_gui.py"),
]


def build_one(name: str, script_rel: str) -> None:
    script = os.path.join(BASE_DIR, script_rel)
    if not os.path.exists(script):
        print(f"[SKIP] 找不到脚本：{script}")
        return

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--onefile",
        "--windowed",
        "--name", name,
        "--distpath", DIST_DIR,
        "--workpath", BUILD_DIR,
        script,
    ]

    print(f"\n>>> 正在打包 {name} ...")
    try:
        subprocess.run(cmd, check=True)
        print(f"[OK] {name}.exe 已输出到 {DIST_DIR}")
    except subprocess.CalledProcessError as e:
        print(f"[FAIL] {name} 打包失败：{e}")


if __name__ == "__main__":
    os.makedirs(DIST_DIR, exist_ok=True)
    os.makedirs(BUILD_DIR, exist_ok=True)

    for name, script_rel in TOOLS:
        build_one(name, script_rel)

    print("\n全部打包流程结束。")
    print(f"产物目录：{DIST_DIR}")