import customtkinter as ctk
from tkinter import filedialog
from PIL import Image, ImageDraw, ImageFont, ImageTk
import tkinter as tk
import os
import subprocess
import json

# 尝试导入 Win11 Mica 特效库
try:
    import win32mica
    HAS_MICA = True
except ImportError:
    HAS_MICA = False

# 兼容新旧 Pillow 版本的重采样滤镜常量
try:
    RESAMPLE_LANCZOS = Image.Resampling.LANCZOS
except AttributeError:
    RESAMPLE_LANCZOS = Image.LANCZOS

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

FONT_FAMILY = "Microsoft YaHei UI"
SETTINGS_FILE = "settings.json"

# ---- 圆形裁剪的超采样配置 ----
CIRCLE_SS_FACTOR = 10
CIRCLE_MAX_BIG_PIXELS = 200_000_000

# ============================================================
# Windows 锁屏预设 —— 基准分辨率 2560 x 1440
# ============================================================
WIN_LOCKSCREEN_BASE_WIDTH = 2560
WIN_LOCKSCREEN_BASE_HEIGHT = 1440

# 在 2560x1440 分辨率下，Win11 锁屏头像直径约 128px
WIN_LOCKSCREEN_BASE_AVATAR_SIZE = 128

# 头像直径占底图高度的比例：128 / 1440 ≈ 0.08889
WIN_LOCKSCREEN_AVATAR_RATIO = WIN_LOCKSCREEN_BASE_AVATAR_SIZE / WIN_LOCKSCREEN_BASE_HEIGHT

# 头像最小直径保护（避免小图上头像变得不可见）
WIN_LOCKSCREEN_MIN_SIZE = 48

# 头像在 2560x1440 下的中心位置：水平居中，垂直 576px（即 40%）
WIN_LOCKSCREEN_BASE_AVATAR_CENTER_Y = 576
WIN_LOCKSCREEN_AVATAR_Y_RATIO = WIN_LOCKSCREEN_BASE_AVATAR_CENTER_Y / WIN_LOCKSCREEN_BASE_HEIGHT  # = 0.4

# ---- 文字颜色预设 ----
TEXT_COLOR_MAP = {
    "白色": (255, 255, 255, 255),
    "黑色": (0, 0, 0, 255),
    "红色": (255, 60, 60, 255),
    "绿色": (60, 200, 60, 255),
    "蓝色": (60, 120, 255, 255),
    "黄色": (255, 220, 60, 255),
    "灰色": (160, 160, 160, 255),
}

# ---- 微软雅黑字体候选路径 ----
YAHEI_FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\msyhl.ttc",
    r"C:\Windows\Fonts\msyh.ttf",
    "msyh.ttc",
    "msyhbd.ttc",
]

# ---- 位置预设列表 ----
POSITION_PRESETS = [
    "右下角", "左下角", "右上角", "左上角",
    "居中", "居中偏上", "Windows锁屏", "自定义"
]

# ---- 位置百分比定义（相对底图宽高） ----
POSITION_RATIOS = {
    "居中偏上":     (0.5, 0.30),
    # Windows 锁屏位置：水平居中、垂直 40%（基于 2560x1440 基准重写）
    "Windows锁屏":  (0.5, WIN_LOCKSCREEN_AVATAR_Y_RATIO),
}

# ---- 大小预设列表 ----
SIZE_PRESETS = ["10%", "20%", "30%", "40%", "50%", "Windows锁屏", "原始大小"]


def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            pass
    return {}

def save_settings(settings):
    try:
        with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(settings, f, indent=4)
    except:
        pass

def load_yahei_font(size):
    """加载微软雅黑字体，失败时回退到系统默认。"""
    for path in YAHEI_FONT_CANDIDATES:
        try:
            return ImageFont.truetype(path, size)
        except (OSError, IOError):
            continue
    try:
        return ImageFont.load_default()
    except Exception:
        return None


class CustomDialog(ctk.CTkToplevel):
    def __init__(self, master, title, message, msg_type="info", open_folder_callback=None):
        super().__init__(master)
        self.title("")
        self.geometry("380x240")
        self.resizable(False, False)
        self.overrideredirect(True)
        self.attributes("-topmost", True)

        bg = ("#ffffff", "#2b2b2b")
        fg = ("#111111", "#ffffff")
        border = ("#cccccc", "#444444")

        self.configure(fg_color=bg, corner_radius=12, border_width=1, border_color=border)

        header = ctk.CTkFrame(self, fg_color="transparent", height=40)
        header.pack(fill="x", padx=15, pady=(10, 0))

        icon_color = "#0078D4" if msg_type == "info" else "#ff3333"
        icon_text = "ℹ" if msg_type == "info" else "✕"

        ctk.CTkLabel(header, text=icon_text, font=(FONT_FAMILY, 20, "bold"), text_color=icon_color).pack(side="left")
        ctk.CTkLabel(header, text=title, font=(FONT_FAMILY, 16, "bold"), text_color=fg).pack(side="left", padx=10)

        close_btn = ctk.CTkButton(header, text="✕", width=25, height=25, fg_color="transparent", hover_color=("#e0e0e0", "#404040"), text_color=fg, font=(FONT_FAMILY, 12), command=self.destroy)
        close_btn.pack(side="right")

        body = ctk.CTkLabel(self, text=message, font=(FONT_FAMILY, 14), text_color=fg, wraplength=320, justify="left")
        body.pack(padx=20, pady=20, expand=True, fill="both", anchor="w")

        button_frame = ctk.CTkFrame(self, fg_color="transparent")
        button_frame.pack(pady=(0, 15))

        if open_folder_callback:
            open_btn = ctk.CTkButton(
                button_frame,
                text="打开目录并选中",
                font=(FONT_FAMILY, 14),
                height=36,
                corner_radius=8,
                fg_color=("#e0e0e0", "#404040"),
                hover_color=("#d0d0d0", "#505050"),
                text_color=("#111111", "#ffffff"),
                command=open_folder_callback
            )
            open_btn.pack(side="left", padx=(0, 10))

        ok_btn = ctk.CTkButton(
            button_frame,
            text="确定",
            font=(FONT_FAMILY, 14, "bold"),
            height=36,
            corner_radius=8,
            fg_color="#0078D4",
            hover_color="#006CBE",
            command=self.destroy
        )
        ok_btn.pack(side="right")

        self.withdraw()
        self.update_idletasks()

        x = master.winfo_rootx() + (master.winfo_width() // 2) - 190
        y = master.winfo_rooty() + (master.winfo_height() // 2) - 120
        self.geometry(f"+{x}+{y}")

        self.grab_set()
        self.deiconify()
        self.attributes("-alpha", 0.0)
        self.fade_in()

    def fade_in(self):
        alpha = self.attributes("-alpha")
        if alpha < 1.0:
            alpha = min(1.0, alpha + 0.08)
            self.attributes("-alpha", alpha)
            self.after(15, self.fade_in)
        else:
            self.attributes("-alpha", 1.0)


class Win11Cropper(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("图片处理工具箱")

        self.settings = load_settings()

        default_w = self.settings.get('width', 700)
        default_h = self.settings.get('height', 820)

        if 'pos_x' in self.settings and 'pos_y' in self.settings:
            win_x = self.settings['pos_x']
            win_y = self.settings['pos_y']
        else:
            screen_w = self.winfo_screenwidth()
            screen_h = self.winfo_screenheight()
            win_x = (screen_w - default_w) // 2
            win_y = (screen_h - default_h) // 2

        self.geometry(f"{default_w}x{default_h}+{win_x}+{win_y}")
        self.minsize(640, 720)
        self.resizable(True, True)

        self.protocol("WM_DELETE_WINDOW", self.on_close)

        if HAS_MICA:
            try:
                win32mica.apply_mica(self, win32mica.MICA_DEFAULT)
            except Exception:
                pass

        # --- 变量定义 ---
        # 1. 倍数裁剪
        self.crop_input_path = ctk.StringVar()
        self.crop_output_path = ctk.StringVar()
        self.align_x = ctk.StringVar(value="居中")
        self.align_y = ctk.StringVar(value="居中")
        self.multiplier_var = ctk.StringVar(value="128")

        # 2. 圆形裁剪
        self.circle_input_path = ctk.StringVar()
        self.circle_output_path = ctk.StringVar()

        # 3. 图片叠加
        self.overlay_base_path = ctk.StringVar()
        self.overlay_img_path = ctk.StringVar()
        self.overlay_output_path = ctk.StringVar()
        self.overlay_position = ctk.StringVar(value="右下角")
        self.overlay_scale = ctk.StringVar(value="20%")
        self.overlay_x_var = ctk.StringVar(value="0")
        self.overlay_y_var = ctk.StringVar(value="0")

        # 文字
        self.text_size_var = ctk.StringVar(value="32")
        self.text_color_var = ctk.StringVar(value="白色")
        self.text_position_var = ctk.StringVar(value="右下角")
        self.text_x_var = ctk.StringVar(value="0")
        self.text_y_var = ctk.StringVar(value="0")

        # --- 预览状态 ---
        self._preview_scale = 1.0
        self._preview_offset = (0, 0)
        self._preview_base_img = None
        self._preview_overlay_img = None
        self._drag_start = None
        self._drag_item = None
        self._drag_item_start = (0, 0)
        self._suppress_preview = False

        self.create_widgets()

        self.attributes("-alpha", 0.0)
        self.after(20, self.window_fade_in)

    def window_fade_in(self):
        alpha = self.attributes("-alpha")
        if alpha < 1.0:
            alpha = min(1.0, alpha + 0.05)
            self.attributes("-alpha", alpha)
            self.after(20, self.window_fade_in)
        else:
            self.attributes("-alpha", 1.0)

    def on_close(self):
        self.settings['width'] = self.winfo_width()
        self.settings['height'] = self.winfo_height()
        self.settings['pos_x'] = self.winfo_x()
        self.settings['pos_y'] = self.winfo_y()
        save_settings(self.settings)
        self.destroy()

    def create_widgets(self):
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(fill="x", padx=20, pady=(15, 5))
        ctk.CTkLabel(header_frame, text="图片处理工具箱", font=(FONT_FAMILY, 22, "bold")).pack(anchor="w")
        ctk.CTkLabel(header_frame, text="集成倍数裁剪、高精度圆形头像生成、可视化叠加与文字水印功能", font=(FONT_FAMILY, 12), text_color="gray").pack(anchor="w")

        self.tabview = ctk.CTkTabview(self, corner_radius=12, fg_color=("#f9f9f9", "#1e1e1e"))
        self.tabview.pack(fill="both", expand=True, padx=20, pady=(0, 15))

        self.tab_crop = self.tabview.add("倍数裁剪")
        self.tab_circle = self.tabview.add("圆形裁剪")
        self.tab_overlay = self.tabview.add("图片叠加")

        self.setup_crop_tab()
        self.setup_circle_tab()
        self.setup_overlay_tab()

        self.progressbar = ctk.CTkProgressBar(self, height=6, corner_radius=3)
        self.progressbar.pack(fill="x", padx=20, pady=(0, 5))
        self.progressbar.set(0)

        self.lbl_status = ctk.CTkLabel(self, text="就绪，等待操作...", font=(FONT_FAMILY, 12), text_color="gray")
        self.lbl_status.pack(anchor="w", padx=20, pady=(0, 10))

    # ==================== 1. 倍数裁剪选项卡 ====================
    def setup_crop_tab(self):
        card1 = ctk.CTkFrame(self.tab_crop, corner_radius=12, fg_color=("#f3f3f3", "#202020"))
        card1.pack(fill="x", pady=(10, 12))
        card1.columnconfigure(1, weight=1)

        ctk.CTkLabel(card1, text="原图", font=(FONT_FAMILY, 13, "bold")).grid(row=0, column=0, padx=15, pady=15, sticky="w")
        ctk.CTkEntry(card1, textvariable=self.crop_input_path, placeholder_text="点击右侧浏览选择...", font=(FONT_FAMILY, 12), height=32).grid(row=0, column=1, padx=5, sticky="ew")
        ctk.CTkButton(card1, text="选择图片", font=(FONT_FAMILY, 12), width=100, height=32, corner_radius=6, command=self.select_crop_input).grid(row=0, column=2, padx=15)

        ctk.CTkLabel(card1, text="输出", font=(FONT_FAMILY, 13, "bold")).grid(row=1, column=0, padx=15, pady=(0, 15), sticky="w")
        ctk.CTkEntry(card1, textvariable=self.crop_output_path, placeholder_text="点击右侧浏览选择保存路径...", font=(FONT_FAMILY, 12), height=32).grid(row=1, column=1, padx=5, pady=(0, 15), sticky="ew")
        ctk.CTkButton(card1, text="保存位置", font=(FONT_FAMILY, 12), width=100, height=32, corner_radius=6, command=self.select_crop_output).grid(row=1, column=2, padx=15, pady=(0, 15))

        card2 = ctk.CTkFrame(self.tab_crop, corner_radius=12, fg_color=("#f3f3f3", "#202020"))
        card2.pack(fill="x", pady=(0, 12))
        card2.columnconfigure(1, weight=1)

        combo_bg = ("#ffffff", "#333333")
        combo_border = ("#cccccc", "#555555")
        combo_btn = ("#e0e0e0", "#444444")
        combo_hover = ("#d0d0d0", "#555555")

        ctk.CTkLabel(card2, text="水平保留:", font=(FONT_FAMILY, 13, "bold")).grid(row=0, column=0, padx=15, pady=15, sticky="e")
        ctk.CTkComboBox(card2, values=["居中", "靠左", "靠右"], variable=self.align_x, state="readonly", font=(FONT_FAMILY, 12), height=30, fg_color=combo_bg, border_color=combo_border, button_color=combo_btn, button_hover_color=combo_hover, dropdown_fg_color=combo_bg, dropdown_hover_color=combo_hover, dropdown_text_color=("#111111", "#ffffff")).grid(row=0, column=1, padx=5, pady=15, sticky="ew")

        ctk.CTkLabel(card2, text="垂直保留:", font=(FONT_FAMILY, 13, "bold")).grid(row=1, column=0, padx=15, pady=(0, 15), sticky="e")
        ctk.CTkComboBox(card2, values=["居中", "靠上", "靠下"], variable=self.align_y, state="readonly", font=(FONT_FAMILY, 12), height=30, fg_color=combo_bg, border_color=combo_border, button_color=combo_btn, button_hover_color=combo_hover, dropdown_fg_color=combo_bg, dropdown_hover_color=combo_hover, dropdown_text_color=("#111111", "#ffffff")).grid(row=1, column=1, padx=5, pady=(0, 15), sticky="ew")

        ctk.CTkLabel(card2, text="裁剪倍数:", font=(FONT_FAMILY, 13, "bold")).grid(row=2, column=0, padx=15, pady=(0, 15), sticky="e")
        ctk.CTkEntry(card2, textvariable=self.multiplier_var, font=(FONT_FAMILY, 12), height=30, fg_color=combo_bg, border_color=combo_border, text_color=("#111111", "#ffffff")).grid(row=2, column=1, padx=5, pady=(0, 15), sticky="ew")

        ctk.CTkButton(self.tab_crop, text="开始倍数裁剪", font=(FONT_FAMILY, 15, "bold"), height=40, corner_radius=8, fg_color="#0078D4", hover_color="#006CBE", command=self.crop_image).pack(fill="x", pady=(10, 0))

    # ==================== 2. 圆形裁剪选项卡 ====================
    def setup_circle_tab(self):
        card = ctk.CTkFrame(self.tab_circle, corner_radius=12, fg_color=("#f3f3f3", "#202020"))
        card.pack(fill="x", pady=(10, 12))
        card.columnconfigure(1, weight=1)

        ctk.CTkLabel(card, text="原图", font=(FONT_FAMILY, 13, "bold")).grid(row=0, column=0, padx=15, pady=15, sticky="w")
        ctk.CTkEntry(card, textvariable=self.circle_input_path, placeholder_text="选择要裁剪为圆形的图片...", font=(FONT_FAMILY, 12), height=32).grid(row=0, column=1, padx=5, sticky="ew")
        ctk.CTkButton(card, text="选择图片", font=(FONT_FAMILY, 12), width=100, height=32, corner_radius=6, command=self.select_circle_input).grid(row=0, column=2, padx=15)

        ctk.CTkLabel(card, text="输出", font=(FONT_FAMILY, 13, "bold")).grid(row=1, column=0, padx=15, pady=(0, 15), sticky="w")
        ctk.CTkEntry(card, textvariable=self.circle_output_path, placeholder_text="保存为 PNG 以保留透明背景...", font=(FONT_FAMILY, 12), height=32).grid(row=1, column=1, padx=5, pady=(0, 15), sticky="ew")
        ctk.CTkButton(card, text="保存位置", font=(FONT_FAMILY, 12), width=100, height=32, corner_radius=6, command=self.select_circle_output).grid(row=1, column=2, padx=15, pady=(0, 15))

        info_lbl = ctk.CTkLabel(
            self.tab_circle,
            text=(f"提示：圆形裁剪会自动居中裁剪为正方形，并应用圆形遮罩，输出格式建议为 PNG。\n"
                  f"边缘采用 {CIRCLE_SS_FACTOR}x{CIRCLE_SS_FACTOR} = {CIRCLE_SS_FACTOR*CIRCLE_SS_FACTOR} 倍超采样抗锯齿，圆边平滑无毛刺。"),
            font=(FONT_FAMILY, 12), text_color="gray", justify="left"
        )
        info_lbl.pack(anchor="w", padx=15, pady=(0, 15))

        ctk.CTkButton(self.tab_circle, text="生成高精度圆形图片", font=(FONT_FAMILY, 15, "bold"), height=40, corner_radius=8, fg_color="#0078D4", hover_color="#006CBE", command=self.crop_circular).pack(fill="x", pady=(10, 0))

    # ==================== 3. 图片叠加选项卡 ====================
    def setup_overlay_tab(self):
        combo_bg = ("#ffffff", "#333333")
        combo_border = ("#cccccc", "#555555")
        combo_btn = ("#e0e0e0", "#444444")
        combo_hover = ("#d0d0d0", "#555555")

        # ---- 文件选择卡 ----
        file_card = ctk.CTkFrame(self.tab_overlay, corner_radius=12, fg_color=("#f3f3f3", "#202020"))
        file_card.pack(fill="x", pady=(10, 8))
        file_card.columnconfigure(1, weight=1)

        ctk.CTkLabel(file_card, text="底图", font=(FONT_FAMILY, 13, "bold")).grid(row=0, column=0, padx=15, pady=(12, 6), sticky="w")
        ctk.CTkEntry(file_card, textvariable=self.overlay_base_path, placeholder_text="选择背景图片...", font=(FONT_FAMILY, 12), height=32).grid(row=0, column=1, padx=5, pady=(12, 6), sticky="ew")
        ctk.CTkButton(file_card, text="选择底图", font=(FONT_FAMILY, 12), width=100, height=32, corner_radius=6, command=self.select_overlay_base).grid(row=0, column=2, padx=15, pady=(12, 6))

        ctk.CTkLabel(file_card, text="叠加图", font=(FONT_FAMILY, 13, "bold")).grid(row=1, column=0, padx=15, pady=6, sticky="w")
        ctk.CTkEntry(file_card, textvariable=self.overlay_img_path, placeholder_text="选择要叠加的图片（可选）...", font=(FONT_FAMILY, 12), height=32).grid(row=1, column=1, padx=5, pady=6, sticky="ew")
        ctk.CTkButton(file_card, text="选择叠加图", font=(FONT_FAMILY, 12), width=100, height=32, corner_radius=6, command=self.select_overlay_img).grid(row=1, column=2, padx=15, pady=6)

        ctk.CTkLabel(file_card, text="输出", font=(FONT_FAMILY, 13, "bold")).grid(row=2, column=0, padx=15, pady=(6, 12), sticky="w")
        ctk.CTkEntry(file_card, textvariable=self.overlay_output_path, placeholder_text="保存路径...", font=(FONT_FAMILY, 12), height=32).grid(row=2, column=1, padx=5, pady=(6, 12), sticky="ew")
        ctk.CTkButton(file_card, text="保存位置", font=(FONT_FAMILY, 12), width=100, height=32, corner_radius=6, command=self.select_overlay_output).grid(row=2, column=2, padx=15, pady=(6, 12))

        # ---- 预览画布卡 ----
        preview_card = ctk.CTkFrame(self.tab_overlay, corner_radius=12, fg_color=("#f3f3f3", "#202020"))
        preview_card.pack(fill="both", expand=True, pady=(0, 8))

        header_row = ctk.CTkFrame(preview_card, fg_color="transparent")
        header_row.pack(fill="x", padx=15, pady=(10, 4))
        ctk.CTkLabel(header_row, text="预览画布", font=(FONT_FAMILY, 13, "bold")).pack(side="left")
        ctk.CTkLabel(header_row, text="（可直接拖动叠加图和文字调整位置）", font=(FONT_FAMILY, 11), text_color="gray").pack(side="left", padx=(8, 0))

        self.preview_canvas = tk.Canvas(
            preview_card, bg="#1a1a1a", highlightthickness=0,
            height=300, cursor="arrow"
        )
        self.preview_canvas.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.preview_canvas.bind("<Configure>", self.on_canvas_configure)
        self.preview_canvas.bind("<ButtonPress-1>", self.on_canvas_press)
        self.preview_canvas.bind("<B1-Motion>", self.on_canvas_drag)
        self.preview_canvas.bind("<ButtonRelease-1>", self.on_canvas_release)

        # ---- 叠加图设置卡 ----
        overlay_card = ctk.CTkFrame(self.tab_overlay, corner_radius=12, fg_color=("#f3f3f3", "#202020"))
        overlay_card.pack(fill="x", pady=(0, 8))
        ctk.CTkLabel(overlay_card, text="叠加图设置", font=(FONT_FAMILY, 13, "bold")).pack(anchor="w", padx=15, pady=(10, 4))

        overlay_row = ctk.CTkFrame(overlay_card, fg_color="transparent")
        overlay_row.pack(fill="x", padx=15, pady=(0, 12))

        ctk.CTkLabel(overlay_row, text="位置:", font=(FONT_FAMILY, 12, "bold")).pack(side="left", padx=(0, 5))
        ctk.CTkComboBox(overlay_row, values=POSITION_PRESETS, variable=self.overlay_position, state="readonly", font=(FONT_FAMILY, 12), width=130,
                        fg_color=combo_bg, border_color=combo_border, button_color=combo_btn, button_hover_color=combo_hover,
                        dropdown_fg_color=combo_bg, dropdown_hover_color=combo_hover, dropdown_text_color=("#111111", "#ffffff"),
                        command=self.on_overlay_position_change).pack(side="left", padx=5)

        ctk.CTkLabel(overlay_row, text="大小:", font=(FONT_FAMILY, 12, "bold")).pack(side="left", padx=(15, 5))
        ctk.CTkComboBox(overlay_row, values=SIZE_PRESETS, variable=self.overlay_scale, state="readonly", font=(FONT_FAMILY, 12), width=120,
                        fg_color=combo_bg, border_color=combo_border, button_color=combo_btn, button_hover_color=combo_hover,
                        dropdown_fg_color=combo_bg, dropdown_hover_color=combo_hover, dropdown_text_color=("#111111", "#ffffff"),
                        command=lambda _: self.update_preview()).pack(side="left", padx=5)

        # ---- 文字设置卡 ----
        text_card = ctk.CTkFrame(self.tab_overlay, corner_radius=12, fg_color=("#f3f3f3", "#202020"))
        text_card.pack(fill="x", pady=(0, 8))
        text_card.columnconfigure(1, weight=1)

        ctk.CTkLabel(text_card, text="文字添加（微软雅黑）", font=(FONT_FAMILY, 13, "bold")).grid(row=0, column=0, columnspan=4, padx=15, pady=(10, 0), sticky="w")
        ctk.CTkLabel(text_card, text="留空则不添加文字", font=(FONT_FAMILY, 11), text_color="gray").grid(row=1, column=0, columnspan=4, padx=15, pady=(0, 6), sticky="w")

        ctk.CTkLabel(text_card, text="内容:", font=(FONT_FAMILY, 12, "bold")).grid(row=2, column=0, padx=15, pady=6, sticky="ne")
        self.text_content = ctk.CTkTextbox(
            text_card, height=60, font=(FONT_FAMILY, 12),
            fg_color=combo_bg, border_color=combo_border, text_color=("#111111", "#ffffff"),
            corner_radius=6, border_width=1
        )
        self.text_content.grid(row=2, column=1, columnspan=3, padx=5, pady=6, sticky="ew")
        self.text_content.bind("<KeyRelease>", lambda e: self.after(200, self.update_preview))

        ctk.CTkLabel(text_card, text="字号:", font=(FONT_FAMILY, 12, "bold")).grid(row=3, column=0, padx=15, pady=6, sticky="w")
        e_size = ctk.CTkEntry(text_card, textvariable=self.text_size_var, font=(FONT_FAMILY, 12), height=30,
                              fg_color=combo_bg, border_color=combo_border, text_color=("#111111", "#ffffff"))
        e_size.grid(row=3, column=1, padx=5, pady=6, sticky="ew")
        e_size.bind("<KeyRelease>", lambda e: self.after(200, self.update_preview))

        ctk.CTkLabel(text_card, text="颜色:", font=(FONT_FAMILY, 12, "bold")).grid(row=3, column=2, padx=(10, 5), pady=6, sticky="e")
        ctk.CTkComboBox(text_card, values=list(TEXT_COLOR_MAP.keys()), variable=self.text_color_var, state="readonly", font=(FONT_FAMILY, 12), width=90,
                        fg_color=combo_bg, border_color=combo_border, button_color=combo_btn, button_hover_color=combo_hover,
                        dropdown_fg_color=combo_bg, dropdown_hover_color=combo_hover, dropdown_text_color=("#111111", "#ffffff"),
                        command=lambda _: self.update_preview()).grid(row=3, column=3, padx=(0, 15), pady=6, sticky="w")

        ctk.CTkLabel(text_card, text="位置:", font=(FONT_FAMILY, 12, "bold")).grid(row=4, column=0, padx=15, pady=(6, 12), sticky="w")
        ctk.CTkComboBox(text_card, values=POSITION_PRESETS,
                        variable=self.text_position_var, state="readonly", font=(FONT_FAMILY, 12),
                        fg_color=combo_bg, border_color=combo_border, button_color=combo_btn, button_hover_color=combo_hover,
                        dropdown_fg_color=combo_bg, dropdown_hover_color=combo_hover, dropdown_text_color=("#111111", "#ffffff"),
                        command=self.on_text_position_change).grid(row=4, column=1, padx=5, pady=(6, 12), sticky="ew")

        ctk.CTkLabel(text_card, text="（基准分辨率：2560×1440）",
                     font=(FONT_FAMILY, 11), text_color="gray").grid(row=4, column=2, columnspan=2, padx=(10, 15), pady=(6, 12), sticky="w")

        ctk.CTkButton(self.tab_overlay, text="开始处理", font=(FONT_FAMILY, 15, "bold"), height=40, corner_radius=8, fg_color="#0078D4", hover_color="#006CBE", command=self.overlay_images).pack(fill="x", pady=(5, 0))

    # ==================== 叠加图尺寸解析 ====================
    def _resolve_overlay_size(self, base_w, base_h, ov_w, ov_h):
        """
        根据“大小”下拉框设置，返回叠加图的目标尺寸 (w, h)。
        支持：百分比（基于底图宽度）、Windows锁屏（基于底图高度，基准 2560x1440）、原始大小。
        """
        scale_str = self.overlay_scale.get()

        if scale_str == "原始大小":
            return ov_w, ov_h

        if scale_str == "Windows锁屏":
            # 基于 2560x1440 基准：128px 头像；按底图高度等比缩放
            size = max(WIN_LOCKSCREEN_MIN_SIZE, int(base_h * WIN_LOCKSCREEN_AVATAR_RATIO))
            return size, size

        # 百分比
        try:
            s = int(scale_str.replace("%", "")) / 100.0
        except ValueError:
            s = 0.2
        w = max(1, int(base_w * s))
        h = max(1, int(ov_h * (w / ov_w)))
        return w, h

    def _get_scaled_overlay_size(self, base_w, base_h=None):
        """便捷方法：读取叠加图原尺寸并解析出目标尺寸。"""
        path = self.overlay_img_path.get()
        if not path or not os.path.exists(path):
            return None
        try:
            ov = Image.open(path)
        except Exception:
            return None

        if base_h is None:
            base_size = self._get_base_size()
            base_h = base_size[1] if base_size else WIN_LOCKSCREEN_BASE_HEIGHT

        return self._resolve_overlay_size(base_w, base_h, ov.width, ov.height)

    # ==================== 预览画布相关 ====================
    def on_canvas_configure(self, event):
        self.update_preview()

    def _get_base_size(self):
        path = self.overlay_base_path.get()
        if not path or not os.path.exists(path):
            return None
        try:
            img = Image.open(path)
            return img.size
        except Exception:
            return None

    def update_preview(self):
        """重建整个预览画布。"""
        if not hasattr(self, "preview_canvas"):
            return
        if self._suppress_preview:
            return
        canvas = self.preview_canvas
        canvas.delete("all")

        cw = canvas.winfo_width()
        ch = canvas.winfo_height()
        if cw < 30 or ch < 30:
            return

        base_path = self.overlay_base_path.get()
        if not base_path or not os.path.exists(base_path):
            canvas.create_text(cw // 2, ch // 2, text="请选择底图以预览", fill="#888", font=(FONT_FAMILY, 12))
            return

        try:
            base_img = Image.open(base_path).convert("RGBA")
        except Exception as e:
            canvas.create_text(cw // 2, ch // 2, text=f"无法加载底图: {e}", fill="#f66", font=(FONT_FAMILY, 12))
            return

        scale = min((cw - 20) / base_img.width, (ch - 20) / base_img.height, 1.0)
        self._preview_scale = scale

        disp_w = max(1, int(base_img.width * scale))
        disp_h = max(1, int(base_img.height * scale))
        ox = (cw - disp_w) // 2
        oy = (ch - disp_h) // 2
        self._preview_offset = (ox, oy)

        resized = base_img.resize((disp_w, disp_h), RESAMPLE_LANCZOS)
        self._preview_base_img = ImageTk.PhotoImage(resized)
        canvas.create_image(ox, oy, anchor="nw", image=self._preview_base_img, tags=("base",))

        # ---- 绘制叠加图 ----
        overlay_path = self.overlay_img_path.get()
        if overlay_path and os.path.exists(overlay_path):
            scaled_size = self._get_scaled_overlay_size(base_img.width, base_img.height)
            if scaled_size:
                try:
                    ov = Image.open(overlay_path).convert("RGBA")
                    ov = ov.resize(scaled_size, RESAMPLE_LANCZOS)

                    ix, iy = self._parse_int(self.overlay_x_var.get(), 0), self._parse_int(self.overlay_y_var.get(), 0)
                    if ix == 0 and iy == 0 and self.overlay_position.get() != "自定义":
                        ix, iy = self._calc_preset_pos(
                            self.overlay_position.get(),
                            base_img.width, base_img.height,
                            scaled_size[0], scaled_size[1]
                        )
                        self.overlay_x_var.set(str(ix))
                        self.overlay_y_var.set(str(iy))

                    cx = ox + int(ix * scale)
                    cy = oy + int(iy * scale)
                    disp_ow = max(1, int(scaled_size[0] * scale))
                    disp_oh = max(1, int(scaled_size[1] * scale))
                    disp_ov = ov.resize((disp_ow, disp_oh), RESAMPLE_LANCZOS)
                    self._preview_overlay_img = ImageTk.PhotoImage(disp_ov)

                    canvas.create_image(cx, cy, anchor="nw", image=self._preview_overlay_img, tags=("overlay",))
                except Exception as e:
                    print(f"叠加图预览失败: {e}")

        # ---- 绘制文字 ----
        text = self.text_content.get("1.0", "end").strip()
        if text:
            try:
                font_size = self._parse_int(self.text_size_var.get(), 32)
            except Exception:
                font_size = 32

            font_img = load_yahei_font(font_size)
            tw, th = self._measure_text(text, font_img)

            ix, iy = self._parse_int(self.text_x_var.get(), 0), self._parse_int(self.text_y_var.get(), 0)
            if ix == 0 and iy == 0 and self.text_position_var.get() != "自定义":
                ix, iy = self._calc_preset_pos(
                    self.text_position_var.get(),
                    base_img.width, base_img.height,
                    tw, th
                )
                self.text_x_var.set(str(ix))
                self.text_y_var.set(str(iy))

            cx = ox + int(ix * scale)
            cy = oy + int(iy * scale)

            disp_font_size = max(8, int(font_size * scale))
            color = TEXT_COLOR_MAP.get(self.text_color_var.get(), (255, 255, 255, 255))
            color_hex = "#{:02x}{:02x}{:02x}".format(color[0], color[1], color[2])

            stroke = max(1, disp_font_size // 20)
            for dx in range(-stroke, stroke + 1):
                for dy in range(-stroke, stroke + 1):
                    if dx == 0 and dy == 0:
                        continue
                    canvas.create_text(
                        cx + dx, cy + dy, text=text, fill="#000",
                        font=(FONT_FAMILY, -disp_font_size),
                        anchor="nw", justify="left"
                    )
            canvas.create_text(
                cx, cy, text=text, fill=color_hex,
                font=(FONT_FAMILY, -disp_font_size),
                anchor="nw", justify="left", tags=("text",)
            )

        canvas.configure(cursor="arrow")

    def _measure_text(self, text, font):
        if font is None:
            return (0, 0)
        try:
            temp = Image.new("L", (1, 1))
            d = ImageDraw.Draw(temp)
            bbox = d.multiline_textbbox((0, 0), text, font=font)
            return (bbox[2] - bbox[0], bbox[3] - bbox[1])
        except Exception:
            return (0, 0)

    def _parse_int(self, s, default=0):
        try:
            return int(float(str(s).strip()))
        except (ValueError, TypeError):
            return default

    def _calc_preset_pos(self, preset, base_w, base_h, item_w, item_h):
        """根据预设名称计算图像空间中的左上角位置。"""
        margin = 20

        # 特殊百分比位置（居中偏上 / Windows锁屏）
        if preset in POSITION_RATIOS:
            x_ratio, y_ratio = POSITION_RATIOS[preset]
            cx = int(base_w * x_ratio)
            cy = int(base_h * y_ratio)
            return cx - item_w // 2, cy - item_h // 2

        # 传统预设位置（边距固定）
        if preset == "右下角":
            return base_w - item_w - margin, base_h - item_h - margin
        if preset == "左下角":
            return margin, base_h - item_h - margin
        if preset == "右上角":
            return base_w - item_w - margin, margin
        if preset == "左上角":
            return margin, margin
        if preset == "居中":
            return (base_w - item_w) // 2, (base_h - item_h) // 2
        return 20, 20

    # ---- 拖动交互 ----
    def on_canvas_press(self, event):
        canvas = self.preview_canvas
        items = canvas.find_overlapping(event.x, event.y, event.x, event.y)
        self._drag_item = None
        for item in reversed(items):
            tags = canvas.gettags(item)
            if "text" in tags:
                self._drag_item = "text"
                break
            if "overlay" in tags:
                self._drag_item = "overlay"
                break

        if self._drag_item:
            self._drag_start = (event.x, event.y)
            if self._drag_item == "text":
                self._drag_item_start = (
                    self._parse_int(self.text_x_var.get()),
                    self._parse_int(self.text_y_var.get())
                )
            else:
                self._drag_item_start = (
                    self._parse_int(self.overlay_x_var.get()),
                    self._parse_int(self.overlay_y_var.get())
                )
            canvas.configure(cursor="fleur")

    def on_canvas_drag(self, event):
        if not self._drag_item or self._drag_start is None:
            return

        scale = self._preview_scale
        if scale <= 0:
            return

        dx = event.x - self._drag_start[0]
        dy = event.y - self._drag_start[1]
        new_x = self._drag_item_start[0] + int(dx / scale)
        new_y = self._drag_item_start[1] + int(dy / scale)

        if self._drag_item == "text":
            self.text_x_var.set(str(new_x))
            self.text_y_var.set(str(new_y))
            self._suppress_preview = True
            self.text_position_var.set("自定义")
            self._suppress_preview = False
        else:
            self.overlay_x_var.set(str(new_x))
            self.overlay_y_var.set(str(new_y))
            self._suppress_preview = True
            self.overlay_position.set("自定义")
            self._suppress_preview = False

        ox, oy = self._preview_offset
        cx = ox + int(new_x * scale)
        cy = oy + int(new_y * scale)
        tag = "text" if self._drag_item == "text" else "overlay"
        for item in self.preview_canvas.find_withtag(tag):
            self.preview_canvas.coords(item, cx, cy)

    def on_canvas_release(self, event):
        if self._drag_item:
            self.preview_canvas.configure(cursor="arrow")
        self._drag_item = None
        self._drag_start = None

    def on_overlay_position_change(self, choice):
        """预设位置变更：计算并设置坐标，刷新预览。"""
        if choice == "自定义":
            return
        base_size = self._get_base_size()
        if not base_size:
            return
        ov_size = self._get_scaled_overlay_size(base_size[0], base_size[1])
        if not ov_size:
            return
        ix, iy = self._calc_preset_pos(choice, base_size[0], base_size[1], ov_size[0], ov_size[1])
        self.overlay_x_var.set(str(ix))
        self.overlay_y_var.set(str(iy))
        self.update_preview()

    def on_text_position_change(self, choice):
        """文字预设位置变更。"""
        if choice == "自定义":
            return
        base_size = self._get_base_size()
        if not base_size:
            return
        text = self.text_content.get("1.0", "end").strip()
        if not text:
            return
        try:
            font_size = self._parse_int(self.text_size_var.get(), 32)
        except Exception:
            font_size = 32
        tw, th = self._measure_text(text, load_yahei_font(font_size))
        ix, iy = self._calc_preset_pos(choice, base_size[0], base_size[1], tw, th)
        self.text_x_var.set(str(ix))
        self.text_y_var.set(str(iy))
        self.update_preview()

    # ==================== 通用方法 ====================
    def animate_progress(self, status_texts, success_text="处理成功！"):
        self.progressbar.set(0)
        self.lbl_status.configure(text=status_texts[0], text_color="gray")
        self.progress_value = 0

        def update():
            if self.progress_value < 1.0:
                self.progress_value += 0.05
                if self.progress_value < 0.5:
                    self.lbl_status.configure(text=status_texts[0])
                elif self.progress_value < 0.8:
                    self.lbl_status.configure(text=status_texts[1])
                else:
                    self.lbl_status.configure(text=status_texts[2])
                self.progressbar.set(self.progress_value)
                self.after(20, update)
            else:
                self.lbl_status.configure(text=success_text, text_color="#00A36C")
                self.after(1000, lambda: self.lbl_status.configure(text="等待操作...", text_color="gray"))

        update()

    def open_and_select_file(self, output_file):
        if os.path.exists(output_file):
            subprocess.Popen(f'explorer /select,"{output_file}"')
        else:
            folder_path = os.path.dirname(output_file)
            if os.path.exists(folder_path):
                os.startfile(folder_path)

    # ==================== 1. 倍数裁剪逻辑 ====================
    def select_crop_input(self):
        path = filedialog.askopenfilename(title="选择原图", filetypes=[("图片", "*.jpg *.jpeg *.png *.bmp *.webp")])
        if path:
            self.crop_input_path.set(path)
            if not self.crop_output_path.get():
                base, ext = os.path.splitext(path)
                self.crop_output_path.set(f"{base}_cropped{ext}")

    def select_crop_output(self):
        path = filedialog.asksaveasfilename(title="保存图片", defaultextension=".png", filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg")])
        if path:
            self.crop_output_path.set(path)

    def crop_image(self):
        input_file, output_file = self.crop_input_path.get(), self.crop_output_path.get()

        try:
            multiplier = int(self.multiplier_var.get())
            if multiplier <= 0:
                raise ValueError
        except ValueError:
            CustomDialog(self, "错误", "请输入有效的大于0的整数倍数！", msg_type="error")
            return

        if not input_file or not output_file:
            CustomDialog(self, "错误", "请先选择原图和保存路径！", msg_type="error")
            return

        try:
            self.animate_progress(["正在读取图片...", f"计算 {multiplier} 倍数尺寸...", "正在裁剪并保存..."])
            img = Image.open(input_file)
            width, height = img.size
            new_width = (width // multiplier) * multiplier
            new_height = (height // multiplier) * multiplier

            if new_width == 0 or new_height == 0:
                CustomDialog(self, "错误", f"图片尺寸（{width}x{height}）太小，无法整除 {multiplier} 倍数！", msg_type="error")
                return

            align_x_map = {"居中": "center", "靠左": "left", "靠右": "right"}
            align_y_map = {"居中": "center", "靠上": "top", "靠下": "bottom"}

            align_x = align_x_map[self.align_x.get()]
            align_y = align_y_map[self.align_y.get()]

            left = 0 if align_x == "left" else (width - new_width) if align_x == "right" else (width - new_width) // 2
            top = 0 if align_y == "top" else (height - new_height) if align_y == "bottom" else (height - new_height) // 2

            img.crop((left, top, left + new_width, top + new_height)).save(output_file)

            self.after(1200, lambda: CustomDialog(
                self, "完成", f"裁剪完成！\n新尺寸：{new_width}x{new_height}\n已保存至：\n{output_file}",
                open_folder_callback=lambda: self.open_and_select_file(output_file)
            ))
        except Exception as e:
            self.lbl_status.configure(text="处理失败", text_color="red")
            CustomDialog(self, "错误", str(e), msg_type="error")

    # ==================== 2. 圆形裁剪逻辑（高精度） ====================
    def select_circle_input(self):
        path = filedialog.askopenfilename(title="选择图片", filetypes=[("图片", "*.jpg *.jpeg *.png *.bmp *.webp")])
        if path:
            self.circle_input_path.set(path)
            if not self.circle_output_path.get():
                base, _ = os.path.splitext(path)
                self.circle_output_path.set(f"{base}_circle.png")

    def select_circle_output(self):
        path = filedialog.asksaveasfilename(title="保存圆形图片", defaultextension=".png", filetypes=[("PNG", "*.png")])
        if path:
            self.circle_output_path.set(path)

    def crop_circular(self):
        input_file, output_file = self.circle_input_path.get(), self.circle_output_path.get()

        if not input_file or not output_file:
            CustomDialog(self, "错误", "请先选择原图和保存路径！", msg_type="error")
            return

        try:
            self.animate_progress(["正在读取图片...", "正在生成高精度圆形遮罩...", "正在降采样并保存..."])

            img = Image.open(input_file).convert("RGBA")

            size = min(img.size)
            left = (img.width - size) // 2
            top = (img.height - size) // 2
            img = img.crop((left, top, left + size, top + size))

            ss_factor = CIRCLE_SS_FACTOR
            while (size * ss_factor) ** 2 > CIRCLE_MAX_BIG_PIXELS and ss_factor > 1:
                ss_factor -= 1
            big_size = size * ss_factor

            big_mask = Image.new("L", (big_size, big_size), 0)
            draw = ImageDraw.Draw(big_mask)
            draw.ellipse((0, 0, big_size - 1, big_size - 1), fill=255)

            mask = big_mask.resize((size, size), RESAMPLE_LANCZOS)
            img.putalpha(mask)

            if not output_file.lower().endswith('.png'):
                output_file += '.png'
                self.circle_output_path.set(output_file)

            img.save(output_file, "PNG")

            self.after(1200, lambda: CustomDialog(
                self, "完成",
                (f"高精度圆形裁剪完成！\n"
                 f"图片尺寸：{size} x {size}\n"
                 f"遮罩分辨率：{big_size} x {big_size}\n"
                 f"边缘抗锯齿：{ss_factor}x{ss_factor} = {ss_factor * ss_factor} 倍超采样\n"
                 f"已保存至：\n{output_file}"),
                open_folder_callback=lambda: self.open_and_select_file(output_file)
            ))
        except Exception as e:
            self.lbl_status.configure(text="处理失败", text_color="red")
            CustomDialog(self, "错误", str(e), msg_type="error")

    # ==================== 3. 图片叠加 + 文字逻辑 ====================
    def select_overlay_base(self):
        path = filedialog.askopenfilename(title="选择底图", filetypes=[("图片", "*.jpg *.jpeg *.png *.bmp *.webp")])
        if path:
            self.overlay_base_path.set(path)
            if not self.overlay_output_path.get():
                base, _ = os.path.splitext(path)
                self.overlay_output_path.set(f"{base}_overlay.png")
            self.overlay_x_var.set("0")
            self.overlay_y_var.set("0")
            self.text_x_var.set("0")
            self.text_y_var.set("0")
            self.after(50, self.update_preview)

    def select_overlay_img(self):
        path = filedialog.askopenfilename(title="选择叠加图", filetypes=[("图片", "*.jpg *.jpeg *.png *.bmp *.webp")])
        if path:
            self.overlay_img_path.set(path)
            self.overlay_x_var.set("0")
            self.overlay_y_var.set("0")
            self.after(50, self.update_preview)

    def select_overlay_output(self):
        path = filedialog.asksaveasfilename(title="保存叠加图片", defaultextension=".png", filetypes=[("PNG", "*.png")])
        if path:
            self.overlay_output_path.set(path)

    def _draw_text_on_image(self, base_img, text, font_size, color_rgba, x, y):
        """在 base_img 上以 (x, y) 为左上角绘制多行文字。"""
        font = load_yahei_font(font_size)
        if font is None:
            return base_img

        draw = ImageDraw.Draw(base_img)
        stroke_width = max(1, font_size // 20)

        try:
            draw.multiline_text(
                (x, y), text, font=font, fill=color_rgba,
                stroke_width=stroke_width, stroke_fill=(0, 0, 0, 255),
                align="left"
            )
        except TypeError:
            draw.multiline_text((x, y), text, font=font, fill=color_rgba, align="left")

        return base_img

    def overlay_images(self):
        base_path = self.overlay_base_path.get()
        overlay_path = self.overlay_img_path.get()
        output_path = self.overlay_output_path.get()
        text_content = self.text_content.get("1.0", "end").strip()

        has_overlay = bool(overlay_path and os.path.exists(overlay_path))
        has_text = bool(text_content)

        if not base_path or not output_path:
            CustomDialog(self, "错误", "请先选择底图和保存路径！", msg_type="error")
            return

        if not has_overlay and not has_text:
            CustomDialog(self, "错误", "请至少添加一张叠加图或一段文字！", msg_type="error")
            return

        try:
            self.animate_progress(["正在读取图片...", "正在缩放/定位叠加图...", "正在绘制文字并保存..."])

            base = Image.open(base_path).convert("RGBA")

            # ---- 1. 叠加图片 ----
            if has_overlay:
                overlay_orig = Image.open(overlay_path).convert("RGBA")

                target_size = self._resolve_overlay_size(
                    base.width, base.height,
                    overlay_orig.width, overlay_orig.height
                )
                overlay = overlay_orig.resize(target_size, RESAMPLE_LANCZOS)

                ox = self._parse_int(self.overlay_x_var.get(), 0)
                oy = self._parse_int(self.overlay_y_var.get(), 0)

                if ox == 0 and oy == 0 and self.overlay_position.get() != "自定义":
                    ox, oy = self._calc_preset_pos(
                        self.overlay_position.get(),
                        base.width, base.height,
                        overlay.width, overlay.height
                    )

                base.paste(overlay, (ox, oy), overlay)

            # ---- 2. 添加文字 ----
            if has_text:
                font_size = self._parse_int(self.text_size_var.get(), 32)
                if font_size <= 0:
                    font_size = 32

                color_rgba = TEXT_COLOR_MAP.get(self.text_color_var.get(), (255, 255, 255, 255))
                tx = self._parse_int(self.text_x_var.get(), 0)
                ty = self._parse_int(self.text_y_var.get(), 0)

                if tx == 0 and ty == 0 and self.text_position_var.get() != "自定义":
                    tw, th = self._measure_text(text_content, load_yahei_font(font_size))
                    tx, ty = self._calc_preset_pos(
                        self.text_position_var.get(),
                        base.width, base.height, tw, th
                    )

                base = self._draw_text_on_image(base, text_content, font_size, color_rgba, tx, ty)

            # ---- 3. 保存 ----
            if not output_path.lower().endswith('.png'):
                output_path += '.png'
                self.overlay_output_path.set(output_path)

            base.save(output_path, "PNG")

            summary = []
            if has_overlay:
                size_str = self.overlay_scale.get()
                if size_str == "Windows锁屏":
                    # 报告实际计算出的头像直径
                    actual_size = max(
                        WIN_LOCKSCREEN_MIN_SIZE,
                        int(base.height * WIN_LOCKSCREEN_AVATAR_RATIO)
                    )
                    size_str = f"Windows锁屏 ({actual_size}px)"
                summary.append(f"✓ 叠加图已合成 (大小: {size_str}, 位置: {self.overlay_x_var.get()}, {self.overlay_y_var.get()})")
            if has_text:
                summary.append(f"✓ 文字已添加 (位置: {self.text_x_var.get()}, {self.text_y_var.get()})")
            summary.append(f"已保存至：\n{output_path}")

            self.after(1200, lambda: CustomDialog(
                self, "完成", "\n".join(summary),
                open_folder_callback=lambda: self.open_and_select_file(output_path)
            ))
        except Exception as e:
            self.lbl_status.configure(text="处理失败", text_color="red")
            CustomDialog(self, "错误", str(e), msg_type="error")


if __name__ == "__main__":
    app = Win11Cropper()
    app.mainloop()