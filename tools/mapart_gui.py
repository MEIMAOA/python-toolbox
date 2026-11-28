"""
Minecraft 地图画生成器 - 全自动尺寸版
功能：图片转地图画，支持立体/平板/纯数据模式，导出 .dat / NBT / 命令列表 / 预览图
特点：地图尺寸完全由图片分辨率自动决定（长边≤512），用户无需调节宽高
界面：左右分栏，左侧设置，右侧预览+日志，自动适配系统深/浅色主题
依赖：pip install pillow numpy ttkbootstrap
"""

import os
import sys
import json
import struct
import zlib
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import List, Tuple, Dict, Optional
import ctypes
import winreg
import threading

import numpy as np
from PIL import Image, ImageTk

# ---------- 检测 ttkbootstrap ----------
try:
    import ttkbootstrap as tb
    from ttkbootstrap.constants import *
except ImportError:
    print("错误：未安装 ttkbootstrap，请运行：pip install ttkbootstrap")
    sys.exit(1)

# ===================== 核心算法模块 =====================

class ColorSpace(Enum):
    RGB = "rgb"
    HSV = "hsv"
    LAB = "lab"

class MapArtType(Enum):
    FLAT = "flat"
    STEREO = "stereo"
    PURE = "pure"

@dataclass
class MapArtConfig:
    width: int = 128
    height: int = 128
    map_version: str = "1.17"
    map_type: MapArtType = MapArtType.STEREO
    color_space: ColorSpace = ColorSpace.LAB
    height_scale: float = 4.0
    smooth_iterations: int = 2

def get_map_colors(version: str = "1.17") -> List[Tuple[int, int, int]]:
    """返回 244 色简化调色板（实际生产应替换为完整 MC 颜色表）"""
    colors = []
    for i in range(16):
        for j in range(16):
            r = (i * 17) % 256
            g = (j * 17) % 256
            b = ((i + j) * 8) % 256
            colors.append((r, g, b))
    while len(colors) < 244:
        colors.append(colors[len(colors) % len(colors)])
    return colors[:244]

class ColorQuantizer:
    def __init__(self, map_colors: List[Tuple[int, int, int]], color_space: ColorSpace = ColorSpace.LAB):
        self.map_colors = np.array(map_colors, dtype=np.float32)
        self.color_space = color_space

    def rgb_to_lab(self, rgb: np.ndarray) -> np.ndarray:
        rgb = rgb / 255.0
        mask = rgb <= 0.04045
        rgb[mask] = rgb[mask] / 12.92
        rgb[~mask] = ((rgb[~mask] + 0.055) / 1.055) ** 2.4
        x = rgb[:, 0] * 0.4124 + rgb[:, 1] * 0.3576 + rgb[:, 2] * 0.1805
        y = rgb[:, 0] * 0.2126 + rgb[:, 1] * 0.7152 + rgb[:, 2] * 0.0722
        z = rgb[:, 0] * 0.0193 + rgb[:, 1] * 0.1192 + rgb[:, 2] * 0.9505
        x /= 0.95047
        y /= 1.0
        z /= 1.08883
        f = lambda t: t ** (1/3) if t > 0.008856 else (7.787 * t + 16/116)
        lab = np.zeros_like(rgb)
        lab[:, 0] = 116 * f(y) - 16
        lab[:, 1] = 500 * (f(x) - f(y))
        lab[:, 2] = 200 * (f(y) - f(z))
        return lab

    def quantize(self, image: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        h, w = image.shape[:2]
        pixels = image.reshape(-1, 3).astype(np.float32)
        if self.color_space == ColorSpace.LAB:
            pixels_lab = self.rgb_to_lab(pixels)
            map_lab = self.rgb_to_lab(self.map_colors)
            dist = np.sqrt(((pixels_lab[:, None, :] - map_lab[None, :, :]) ** 2).sum(axis=2))
        else:
            dist = np.sqrt(((pixels[:, None, :] - self.map_colors[None, :, :]) ** 2).sum(axis=2))
        indices = np.argmin(dist, axis=1)
        quantized = self.map_colors[indices].astype(np.uint8)
        return quantized.reshape(h, w, 3), indices.reshape(h, w)

class HeightMapGenerator:
    def __init__(self, height_scale: float = 4.0, smooth_iterations: int = 2):
        self.height_scale = height_scale
        self.smooth_iterations = smooth_iterations

    def generate(self, image: np.ndarray) -> np.ndarray:
        if len(image.shape) == 3:
            gray = np.dot(image[..., :3], [0.299, 0.587, 0.114])
        else:
            gray = image
        gray = gray.astype(np.float32) / 255.0
        height = gray * self.height_scale
        for _ in range(self.smooth_iterations):
            height = self._smooth(height)
        return height

    def _smooth(self, h: np.ndarray) -> np.ndarray:
        h2 = h.copy()
        for i in range(1, h.shape[0]-1):
            for j in range(1, h.shape[1]-1):
                h2[i, j] = np.mean(h[i-1:i+2, j-1:j+2])
        return h2

class MapArtGenerator:
    def __init__(self, config: MapArtConfig):
        self.config = config
        self.map_colors = get_map_colors(config.map_version)
        self.quantizer = ColorQuantizer(self.map_colors, config.color_space)
        self.height_gen = HeightMapGenerator(config.height_scale, config.smooth_iterations)

    def load_image(self, path: str) -> np.ndarray:
        img = Image.open(path).convert('RGB')
        img = img.resize((self.config.width, self.config.height), Image.Resampling.LANCZOS)
        return np.array(img)

    def generate(self, image_path: str) -> Dict:
        img = self.load_image(image_path)
        quantized, indices = self.quantizer.quantize(img)
        height = self.height_gen.generate(img)
        if self.config.map_type == MapArtType.FLAT:
            height = np.zeros_like(height)
        return {
            'image': img,
            'quantized': quantized,
            'color_indices': indices,
            'height_map': height,
            'width': self.config.width,
            'height': self.config.height,
            'config': self.config
        }

    def _color_to_block(self, color_idx: int, height: int) -> str:
        blocks = ['minecraft:white_wool', 'minecraft:orange_wool', 'minecraft:magenta_wool',
                  'minecraft:light_blue_wool', 'minecraft:yellow_wool', 'minecraft:lime_wool',
                  'minecraft:pink_wool', 'minecraft:gray_wool', 'minecraft:light_gray_wool',
                  'minecraft:cyan_wool', 'minecraft:purple_wool', 'minecraft:blue_wool',
                  'minecraft:brown_wool', 'minecraft:green_wool', 'minecraft:red_wool',
                  'minecraft:black_wool']
        return blocks[color_idx % len(blocks)]

    def export_map_data(self, result: Dict, output_path: str):
        colors = result['color_indices'].flatten()
        data = bytearray()
        data.extend(struct.pack('>H', 128))
        data.extend(struct.pack('>H', 128))
        for c in colors:
            data.append(int(c) & 0xFF)
        compressed = zlib.compress(bytes(data), 9)
        with open(output_path, 'wb') as f:
            f.write(compressed)

    def export_nbt(self, result: Dict, output_path: str):
        width, height = result['width'], result['height']
        indices = result['color_indices']
        hmap = result['height_map']
        blocks = []
        for y in range(height):
            for x in range(width):
                h = int(hmap[y, x] * 8)
                idx = indices[y, x]
                block = self._color_to_block(idx, h)
                blocks.append({'x': x, 'y': h, 'z': y, 'block': block})
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump({'version': 1, 'size': [width, 8, height], 'blocks': blocks}, f, indent=2)

    def export_commands(self, result: Dict, output_path: str):
        width, height = result['width'], result['height']
        indices = result['color_indices']
        hmap = result['height_map']
        lines = []
        for y in range(height):
            for x in range(width):
                h = int(hmap[y, x] * 8)
                idx = indices[y, x]
                block = self._color_to_block(idx, h)
                lines.append(f"setblock ~{x} ~{h} ~{y} {block}")
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))

    def export_preview(self, result: Dict, output_path: str):
        quant = result['quantized']
        if self.config.map_type == MapArtType.STEREO:
            hmap = result['height_map']
            # 使用 np.any() 判断是否有非零高度，避免数组歧义
            if np.any(hmap):
                shade = (hmap / hmap.max() * 0.3).astype(np.uint8)
                preview = quant.astype(np.float32)
                for c in range(3):
                    preview[:, :, c] = np.clip(preview[:, :, c] + shade * 50, 0, 255)
                preview = preview.astype(np.uint8)
            else:
                preview = quant
        else:
            preview = quant
        Image.fromarray(preview).save(output_path)


# ===================== 图形界面模块 =====================

def get_system_theme() -> str:
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                             r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
        value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
        winreg.CloseKey(key)
        return "light" if value == 1 else "dark"
    except:
        try:
            bg = ctypes.windll.user32.GetSysColor(5)
            r = bg & 0xFF
            g = (bg >> 8) & 0xFF
            b = (bg >> 16) & 0xFF
            brightness = 0.299*r + 0.587*g + 0.114*b
            return "dark" if brightness < 128 else "light"
        except:
            return "light"

# 中英文映射
MAP_TYPE_DISPLAY = {"立体": "stereo", "平板": "flat", "纯地图数据": "pure"}
COLOR_SPACE_DISPLAY = {"LAB": "lab", "RGB": "rgb", "HSV": "hsv"}

class MapArtApp(tb.Window):
    def __init__(self):
        system_theme = get_system_theme()
        self._system_theme = system_theme
        style_theme = "darkly" if system_theme == "dark" else "litera"

        super().__init__(themename=style_theme, title="Minecraft 地图画生成器 - 全自动尺寸")
        self.geometry("1000x720")
        self.minsize(900, 650)

        self.font_family = "Microsoft YaHei"
        self.default_font = (self.font_family, 10)
        self.option_add("*Font", self.default_font)

        # 变量
        self.image_path = tk.StringVar()
        self.output_dir = tk.StringVar(value=os.path.join(os.getcwd(), "output"))
        self.width_var = tk.IntVar(value=128)   # 自动计算
        self.height_var = tk.IntVar(value=128)  # 自动计算
        self.map_type_var = tk.StringVar(value="立体")
        self.color_space_var = tk.StringVar(value="LAB")
        self.height_scale_var = tk.DoubleVar(value=4.0)
        self.smooth_var = tk.BooleanVar(value=True)
        self.preview_mode = tk.StringVar(value="original")

        self.original_img_tk = None
        self.generated_img_tk = None
        self.result_data = None

        self.create_widgets()
        self.log("欢迎使用 Minecraft 地图画生成器 (全自动尺寸版)")
        self.log(f"检测到系统主题：{'深色' if self._system_theme=='dark' else '浅色'}")
        self.log("选择图片后，地图尺寸将自动根据图片分辨率计算（长边≤512）。")

    def create_widgets(self):
        main_pane = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        main_pane.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # ---------- 左面板 ----------
        left_frame = tb.Frame(main_pane, padding=10)
        main_pane.add(left_frame, weight=1)

        left_frame.grid_rowconfigure(3, weight=1)
        left_frame.grid_columnconfigure(1, weight=1)

        tb.Label(left_frame, text="输入图片：", font=self.default_font).grid(row=0, column=0, sticky=tk.W, pady=5)
        tb.Entry(left_frame, textvariable=self.image_path, width=30).grid(row=0, column=1, padx=5, sticky=tk.W)
        tb.Button(left_frame, text="浏览...", command=self.browse_image, bootstyle="primary-outline").grid(row=0, column=2, padx=5)

        tb.Label(left_frame, text="输出目录：", font=self.default_font).grid(row=1, column=0, sticky=tk.W, pady=5)
        tb.Entry(left_frame, textvariable=self.output_dir, width=30).grid(row=1, column=1, padx=5, sticky=tk.W)
        tb.Button(left_frame, text="浏览...", command=self.browse_output, bootstyle="primary-outline").grid(row=1, column=2, padx=5)

        ttk.Separator(left_frame, orient=tk.HORIZONTAL).grid(row=2, column=0, columnspan=3, sticky=tk.EW, pady=10)

        params_frame = tb.Labelframe(left_frame, text="参数设置", padding=10, bootstyle="primary")
        params_frame.grid(row=3, column=0, columnspan=3, sticky=tk.NSEW, pady=5)
        params_frame.grid_columnconfigure(1, weight=1)
        params_frame.grid_columnconfigure(3, weight=1)

        # 显示地图尺寸（只读）
        tb.Label(params_frame, text="地图宽度：").grid(row=0, column=0, sticky=tk.W, padx=(0,5))
        width_entry = tb.Entry(params_frame, textvariable=self.width_var, width=8, state='readonly')
        width_entry.grid(row=0, column=1, padx=5, sticky=tk.W)

        tb.Label(params_frame, text="地图高度：").grid(row=0, column=2, sticky=tk.W, padx=(20,5))
        height_entry = tb.Entry(params_frame, textvariable=self.height_var, width=8, state='readonly')
        height_entry.grid(row=0, column=3, padx=5, sticky=tk.W)

        # 提示信息（占用一行）
        tb.Label(params_frame, text="（尺寸自动由图片分辨率决定）", font=(self.font_family, 8), foreground='gray').grid(row=1, column=0, columnspan=4, sticky=tk.W, pady=2)

        # 地图类型
        tb.Label(params_frame, text="地图类型：").grid(row=2, column=0, sticky=tk.W, pady=8)
        tb.Combobox(params_frame, textvariable=self.map_type_var,
                    values=list(MAP_TYPE_DISPLAY.keys()), state="readonly", width=10).grid(row=2, column=1, padx=5, sticky=tk.W)

        # 颜色空间
        tb.Label(params_frame, text="颜色空间：").grid(row=2, column=2, sticky=tk.W, padx=(20,5))
        tb.Combobox(params_frame, textvariable=self.color_space_var,
                    values=list(COLOR_SPACE_DISPLAY.keys()), state="readonly", width=10).grid(row=2, column=3, padx=5, sticky=tk.W)

        # 高度缩放
        tb.Label(params_frame, text="高度缩放：").grid(row=3, column=0, sticky=tk.W, pady=5)
        tb.Scale(params_frame, from_=0.5, to=10.0, variable=self.height_scale_var,
                 orient=tk.HORIZONTAL, length=100, bootstyle="primary").grid(row=3, column=1, padx=5, sticky=tk.W)
        tb.Label(params_frame, textvariable=self.height_scale_var, width=4).grid(row=3, column=2, padx=5, sticky=tk.W)

        # 平滑
        tb.Checkbutton(params_frame, text="启用高度平滑", variable=self.smooth_var,
                       bootstyle="primary-round-toggle").grid(row=3, column=3, sticky=tk.W, padx=(20,0))

        btn_frame = tb.Frame(left_frame)
        btn_frame.grid(row=4, column=0, columnspan=3, pady=15, sticky=tk.EW)
        tb.Button(btn_frame, text="开始生成", command=self.run_generate,
                  bootstyle="success-outline", width=20).pack(side=tk.LEFT, padx=5)
        self.progress = tb.Progressbar(btn_frame, bootstyle="primary-striped", length=200, mode='indeterminate')
        self.progress.pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)

        # ---------- 右面板 ----------
        right_frame = tb.Frame(main_pane, padding=10)
        main_pane.add(right_frame, weight=2)

        mode_frame = tb.Frame(right_frame)
        mode_frame.pack(fill=tk.X, pady=5)
        tb.Label(mode_frame, text="预览模式：", font=self.default_font).pack(side=tk.LEFT, padx=5)
        tb.Radiobutton(mode_frame, text="原图", variable=self.preview_mode, value="original",
                       command=self.update_preview, bootstyle="primary-outline-toolbutton").pack(side=tk.LEFT, padx=2)
        tb.Radiobutton(mode_frame, text="生成图", variable=self.preview_mode, value="generated",
                       command=self.update_preview, bootstyle="primary-outline-toolbutton").pack(side=tk.LEFT, padx=2)

        preview_frame = tb.Frame(right_frame, bootstyle="secondary")
        preview_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        self.preview_canvas = tk.Canvas(preview_frame, bg='#2b2b2b' if self._system_theme=='dark' else '#f0f0f0',
                                        highlightthickness=0)
        self.preview_canvas.pack(fill=tk.BOTH, expand=True)

        log_frame = tb.Frame(right_frame)
        log_frame.pack(fill=tk.X, pady=5)

        tb.Label(log_frame, text="日志输出：", font=self.default_font).pack(anchor=tk.W)

        try:
            bg_color = self.style.colors.get('bg') or ('#f8f9fa' if self._system_theme=='light' else '#2b2b2b')
            fg_color = self.style.colors.get('fg') or ('#212529' if self._system_theme=='light' else '#f8f9fa')
        except:
            bg_color = '#f8f9fa' if self._system_theme=='light' else '#2b2b2b'
            fg_color = '#212529' if self._system_theme=='light' else '#f8f9fa'

        self.log_text = tk.Text(log_frame, height=7, wrap=tk.WORD,
                                bg=bg_color, fg=fg_color,
                                relief='flat', borderwidth=0)
        scrollbar = tb.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.config(yscrollcommand=scrollbar.set)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(state=tk.DISABLED)

    def browse_image(self):
        path = filedialog.askopenfilename(
            title="选择图片",
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.bmp *.gif *.tiff")]
        )
        if path:
            self.image_path.set(path)
            try:
                img = Image.open(path)
                w, h = img.size
                max_dim = 512
                scale = min(max_dim / max(w, h), 1.0)
                new_w = int(w * scale)
                new_h = int(h * scale)
                new_w = max(16, new_w)
                new_h = max(16, new_h)
                self.width_var.set(new_w)
                self.height_var.set(new_h)
                self.log(f"原始图片尺寸：{w}×{h}，地图尺寸自动设为：{new_w}×{new_h}")
            except Exception as e:
                self.log(f"读取图片失败：{e}")
            self.show_original_preview(path)

    def browse_output(self):
        path = filedialog.askdirectory(title="选择输出目录")
        if path:
            self.output_dir.set(path)

    def show_original_preview(self, path):
        try:
            img = Image.open(path)
            canvas_width = self.preview_canvas.winfo_width() if self.preview_canvas.winfo_width() > 10 else 400
            canvas_height = self.preview_canvas.winfo_height() if self.preview_canvas.winfo_height() > 10 else 300
            img.thumbnail((canvas_width, canvas_height), Image.Resampling.LANCZOS)
            self.original_img_tk = ImageTk.PhotoImage(img)
            self.preview_canvas.delete("all")
            self.preview_canvas.create_image(canvas_width//2, canvas_height//2, image=self.original_img_tk, anchor=tk.CENTER)
            self.preview_mode.set("original")
        except Exception as e:
            self.log(f"预览加载失败：{e}")

    def update_preview(self):
        if self.preview_mode.get() == "original" and self.original_img_tk:
            self.preview_canvas.delete("all")
            self.preview_canvas.create_image(self.preview_canvas.winfo_width()//2, self.preview_canvas.winfo_height()//2,
                                             image=self.original_img_tk, anchor=tk.CENTER)
        elif self.preview_mode.get() == "generated" and self.generated_img_tk:
            self.preview_canvas.delete("all")
            self.preview_canvas.create_image(self.preview_canvas.winfo_width()//2, self.preview_canvas.winfo_height()//2,
                                             image=self.generated_img_tk, anchor=tk.CENTER)

    def log(self, msg: str):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, msg + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
        self.update()

    def run_generate(self):
        img_path = self.image_path.get().strip()
        if not img_path or not os.path.isfile(img_path):
            messagebox.showerror("错误", "请先选择一张有效的图片！")
            return
        out_dir = self.output_dir.get().strip()
        if not out_dir:
            out_dir = "output"
        os.makedirs(out_dir, exist_ok=True)

        try:
            map_type_str = self.map_type_var.get()
            color_space_str = self.color_space_var.get()
            map_type = MapArtType(MAP_TYPE_DISPLAY[map_type_str])
            color_space = ColorSpace(COLOR_SPACE_DISPLAY[color_space_str])

            config = MapArtConfig(
                width=self.width_var.get(),
                height=self.height_var.get(),
                map_type=map_type,
                color_space=color_space,
                height_scale=self.height_scale_var.get(),
                smooth_iterations=2 if self.smooth_var.get() else 0
            )
        except Exception as e:
            messagebox.showerror("参数错误", f"参数设置有误：{e}")
            return

        self.progress.start()
        self.log("开始生成地图画...")
        threading.Thread(target=self._generate_thread, args=(config, img_path, out_dir), daemon=True).start()

    def _generate_thread(self, config, img_path, out_dir):
        try:
            generator = MapArtGenerator(config)
            result = generator.generate(img_path)
            self.result_data = result
            base = Path(img_path).stem

            quant = result['quantized']
            preview_img = Image.fromarray(quant)
            canvas_width = self.preview_canvas.winfo_width() if self.preview_canvas.winfo_width() > 10 else 400
            canvas_height = self.preview_canvas.winfo_height() if self.preview_canvas.winfo_height() > 10 else 300
            preview_img.thumbnail((canvas_width, canvas_height), Image.Resampling.LANCZOS)
            self.generated_img_tk = ImageTk.PhotoImage(preview_img)
            self.after(0, self._update_preview_after_generate)

            preview_path = os.path.join(out_dir, f"{base}_预览.png")
            generator.export_preview(result, preview_path)
            self.log(f"✅ 预览图已保存：{preview_path}")

            dat_path = os.path.join(out_dir, f"{base}.dat")
            generator.export_map_data(result, dat_path)
            self.log(f"✅ 地图数据已保存：{dat_path}")

            nbt_path = os.path.join(out_dir, f"{base}_结构.json")
            generator.export_nbt(result, nbt_path)
            self.log(f"✅ 结构数据已保存：{nbt_path}")

            cmd_path = os.path.join(out_dir, f"{base}_命令.txt")
            generator.export_commands(result, cmd_path)
            self.log(f"✅ 命令列表已保存：{cmd_path}")

            self.log("🎉 全部导出完成！")
            self.after(0, lambda: messagebox.showinfo("完成", "地图画生成成功！\n请查看输出目录。"))
        except Exception as e:
            self.log(f"❌ 生成出错：{e}")
            # 捕获异常对象，避免延迟调用时 e 不可用
            self.after(0, lambda e=e: messagebox.showerror("生成失败", str(e)))
        finally:
            self.after(0, self.progress.stop)

    def _update_preview_after_generate(self):
        if self.generated_img_tk:
            self.preview_canvas.delete("all")
            self.preview_canvas.create_image(self.preview_canvas.winfo_width()//2, self.preview_canvas.winfo_height()//2,
                                             image=self.generated_img_tk, anchor=tk.CENTER)
            self.preview_mode.set("generated")


if __name__ == "__main__":
    try:
        import PIL
        import numpy
    except ImportError:
        print("缺少依赖库，请先安装：pip install pillow numpy")
        sys.exit(1)

    app = MapArtApp()
    app.mainloop()