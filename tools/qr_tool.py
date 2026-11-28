import customtkinter as ctk
from tkinter import filedialog
from PIL import Image, ImageDraw
import qrcode
import barcode
from barcode.writer import ImageWriter
from pyzbar.pyzbar import decode
import os
import json
import ctypes

# 高DPI感知
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")
FONT_FAMILY = "Microsoft YaHei UI"
SETTINGS_FILE = "barcode_settings.json"


def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_settings(settings):
    try:
        with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(settings, f, indent=4)
    except Exception:
        pass


class MultiBarcodeApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("全能条码工具 (开源版)")
        self.settings = load_settings()
        default_w = self.settings.get('width', 820)
        default_h = self.settings.get('height', 780)

        if 'pos_x' in self.settings and 'pos_y' in self.settings:
            win_x, win_y = self.settings['pos_x'], self.settings['pos_y']
        else:
            screen_w, screen_h = self.winfo_screenwidth(), self.winfo_screenheight()
            win_x = (screen_w - default_w) // 2
            win_y = (screen_h - default_h) // 2

        self.geometry(f"{default_w}x{default_h}+{win_x}+{win_y}")
        self.minsize(720, 700)
        self.resizable(True, True)
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.configure(fg_color=("#f3f3f3", "#202020"))

        # ===== 变量 =====
        self.barcode_type_var = ctk.StringVar(value="QR")
        self.width_var = ctk.StringVar(value="300")
        self.height_var = ctk.StringVar(value="300")
        self.fg_hex_var = ctk.StringVar(value="#000000")
        self.bg_hex_var = ctk.StringVar(value="#FFFFFF")
        self.show_text_var = ctk.BooleanVar(value=True)
        self.ec_var = ctk.StringVar(value="M")          # 二维码纠错等级
        self.img_path = ctk.StringVar()
        self.logo_path = ""                              # 中心图片路径

        self.create_widgets()
        self.attributes("-alpha", 0.0)
        self.after(20, self.fade_in)

    # ------------------------------------------------------------------
    # 窗口动画 / 关闭
    # ------------------------------------------------------------------
    def fade_in(self):
        alpha = self.attributes("-alpha")
        if alpha < 1.0:
            alpha = min(1.0, alpha + 0.05)
            self.attributes("-alpha", alpha)
            self.after(20, self.fade_in)

    def on_close(self):
        self.settings['width'] = self.winfo_width()
        self.settings['height'] = self.winfo_height()
        self.settings['pos_x'] = self.winfo_x()
        self.settings['pos_y'] = self.winfo_y()
        save_settings(self.settings)
        self.destroy()

    # ------------------------------------------------------------------
    # 界面搭建
    # ------------------------------------------------------------------
    def create_widgets(self):
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=15)

        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_columnconfigure(1, weight=1)
        main_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            main_frame,
            text="全能条码工具 (生成/识别)",
            font=(FONT_FAMILY, 24, "bold")
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))

        left_col = ctk.CTkFrame(main_frame, fg_color="transparent")
        left_col.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        right_col = ctk.CTkFrame(main_frame, fg_color="transparent")
        right_col.grid(row=1, column=1, sticky="nsew")

        self.create_generator_panel(left_col)
        self.create_recognizer_panel(right_col)

    # -------------------------- 生成面板 -------------------------------
    def create_generator_panel(self, parent):
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(0, weight=1)

        card = ctk.CTkFrame(parent, corner_radius=12, fg_color=("#ffffff", "#2b2b2b"))
        card.grid(row=0, column=0, sticky="nsew")

        ctk.CTkLabel(card, text="生成自定义码", font=(FONT_FAMILY, 16, "bold")) \
            .pack(anchor="w", padx=15, pady=(15, 8))

        # ---- 码制格式 ----
        ctk.CTkLabel(card, text="码制格式:", font=(FONT_FAMILY, 13)).pack(anchor="w", padx=15)
        format_options = [
            "QR",
            "CODE39", "CODE128", "CODABAR", "ITF", "GS1_128",
            "EAN8", "EAN13", "EAN14", "UPCA", "ISBN13", "ISSN",
        ]
        self.type_menu = ctk.CTkOptionMenu(
            card, values=format_options, variable=self.barcode_type_var,
            font=(FONT_FAMILY, 12), height=30, command=self.on_type_change
        )
        self.type_menu.pack(fill="x", padx=15, pady=(5, 8))

        # ---- 输入数据 ----
        ctk.CTkLabel(card, text="输入数据:", font=(FONT_FAMILY, 13)).pack(anchor="w", padx=15)
        self.data_entry = ctk.CTkEntry(
            card, placeholder_text="请输入内容", font=(FONT_FAMILY, 12), height=35
        )
        self.data_entry.pack(fill="x", padx=15, pady=(5, 8))

        # ---- 二维码纠错等级 ----
        ec_frame = ctk.CTkFrame(card, fg_color="transparent")
        ec_frame.pack(fill="x", padx=15, pady=(0, 8))
        ctk.CTkLabel(ec_frame, text="二维码纠错:", font=(FONT_FAMILY, 13)).pack(side="left")
        self.ec_menu = ctk.CTkOptionMenu(
            ec_frame, values=["L", "M", "Q", "H"], variable=self.ec_var,
            width=90, height=30, font=(FONT_FAMILY, 12)
        )
        self.ec_menu.pack(side="left", padx=(10, 0))
        ctk.CTkLabel(
            ec_frame, text="L低 → H高", font=(FONT_FAMILY, 11), text_color="gray"
        ).pack(side="left", padx=(8, 0))

        # ---- 二维码中心图片 ----
        logo_frame = ctk.CTkFrame(card, fg_color="transparent")
        logo_frame.pack(fill="x", padx=15, pady=(0, 8))
        self.logo_btn = ctk.CTkButton(
            logo_frame, text="中心图片", font=(FONT_FAMILY, 12),
            width=90, height=30, command=self.select_logo
        )
        self.logo_btn.pack(side="left")
        self.logo_label = ctk.CTkLabel(
            logo_frame, text="未选择", font=(FONT_FAMILY, 11), text_color="gray"
        )
        self.logo_label.pack(side="left", padx=(10, 0))
        self.logo_clear_btn = ctk.CTkButton(
            logo_frame, text="清除", font=(FONT_FAMILY, 11), width=52, height=30,
            fg_color=("#e2e2e2", "#3a3a3a"),
            text_color=("#333333", "#dddddd"),
            hover_color=("#d2d2d2", "#4a4a4a"),
            command=self.clear_logo
        )
        self.logo_clear_btn.pack(side="left", padx=(8, 0))

        # ---- 尺寸 ----
        ctk.CTkLabel(card, text="尺寸与颜色:", font=(FONT_FAMILY, 13)).pack(anchor="w", padx=15)

        size_frame = ctk.CTkFrame(card, fg_color="transparent")
        size_frame.pack(fill="x", padx=15, pady=5)
        ctk.CTkLabel(size_frame, text="宽:", font=(FONT_FAMILY, 12)).pack(side="left")
        self.width_entry = ctk.CTkEntry(
            size_frame, width=60, textvariable=self.width_var, font=(FONT_FAMILY, 12)
        )
        self.width_entry.pack(side="left", padx=(5, 15))

        ctk.CTkLabel(size_frame, text="高:", font=(FONT_FAMILY, 12)).pack(side="left")
        self.height_entry = ctk.CTkEntry(
            size_frame, width=60, textvariable=self.height_var, font=(FONT_FAMILY, 12)
        )
        self.height_entry.pack(side="left", padx=5)

        # ---- 颜色 ----
        color_frame = ctk.CTkFrame(card, fg_color="transparent")
        color_frame.pack(fill="x", padx=15, pady=5)
        ctk.CTkLabel(color_frame, text="前景:", font=(FONT_FAMILY, 12)).pack(side="left")
        self.fg_entry = ctk.CTkEntry(
            color_frame, width=70, textvariable=self.fg_hex_var, font=(FONT_FAMILY, 12)
        )
        self.fg_entry.pack(side="left", padx=(5, 15))

        ctk.CTkLabel(color_frame, text="背景:", font=(FONT_FAMILY, 12)).pack(side="left")
        self.bg_entry = ctk.CTkEntry(
            color_frame, width=70, textvariable=self.bg_hex_var, font=(FONT_FAMILY, 12)
        )
        self.bg_entry.pack(side="left", padx=5)

        ctk.CTkCheckBox(
            card, text="显示可读文本 (仅一维码)", variable=self.show_text_var,
            font=(FONT_FAMILY, 12)
        ).pack(anchor="w", padx=15, pady=(6, 10))

        self.btn_gen = ctk.CTkButton(
            card, text="生成并保存", font=(FONT_FAMILY, 14, "bold"),
            height=40, corner_radius=8, command=self.generate_barcode
        )
        self.btn_gen.pack(fill="x", padx=15, pady=(2, 10))

        self.preview_label = ctk.CTkLabel(
            card, text="生成预览", text_color="gray", font=(FONT_FAMILY, 12)
        )
        self.preview_label.pack(expand=True, fill="both", padx=15, pady=(5, 6))

        self.gen_status = ctk.CTkLabel(
            card, text="", font=(FONT_FAMILY, 11), text_color="gray"
        )
        self.gen_status.pack(anchor="w", padx=15, pady=(0, 12))

        self.on_type_change()

    # -------------------------- 识别面板 -------------------------------
    def create_recognizer_panel(self, parent):
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(0, weight=1)

        card = ctk.CTkFrame(parent, corner_radius=12, fg_color=("#ffffff", "#2b2b2b"))
        card.grid(row=0, column=0, sticky="nsew")

        ctk.CTkLabel(card, text="识别条码/二维码", font=(FONT_FAMILY, 16, "bold")) \
            .pack(anchor="w", padx=15, pady=(15, 10))

        btn_sel = ctk.CTkButton(
            card, text="选择图片", font=(FONT_FAMILY, 13), command=self.select_image
        )
        btn_sel.pack(fill="x", padx=15, pady=10)

        self.image_label = ctk.CTkLabel(
            card, text="待识别图片预览", text_color="gray", font=(FONT_FAMILY, 12)
        )
        self.image_label.pack(expand=True, fill="both", padx=15, pady=10)

        ctk.CTkLabel(card, text="识别结果:", font=(FONT_FAMILY, 13)) \
            .pack(anchor="w", padx=15)
        self.result_text = ctk.CTkTextbox(
            card, height=140, font=(FONT_FAMILY, 12), wrap="word"
        )
        self.result_text.pack(fill="x", padx=15, pady=(5, 10))

        btn_rec = ctk.CTkButton(
            card, text="开始识别", font=(FONT_FAMILY, 14, "bold"),
            height=40, corner_radius=8, command=self.recognize_barcode
        )
        btn_rec.pack(fill="x", padx=15, pady=(0, 15))

    # ------------------------------------------------------------------
    # 生成面板交互
    # ------------------------------------------------------------------
    def on_type_change(self, value=None):
        """切换码制时更新控件可用状态"""
        is_qr = self.barcode_type_var.get() == "QR"
        state = "normal" if is_qr else "disabled"
        try:
            self.ec_menu.configure(state=state)
            self.logo_btn.configure(state=state)
            self.logo_clear_btn.configure(state=state)
        except Exception:
            pass

    def select_logo(self):
        path = filedialog.askopenfilename(
            title="选择中心图片",
            filetypes=[("图片", "*.png *.jpg *.jpeg *.bmp *.webp *.gif")]
        )
        if not path:
            return
        self.logo_path = path
        name = os.path.basename(path)
        if len(name) > 16:
            name = name[:13] + "..."
        self.logo_label.configure(text=name, text_color=("#333333", "#dddddd"))

    def clear_logo(self):
        self.logo_path = ""
        self.logo_label.configure(text="未选择", text_color="gray")

    def show_msg(self, text):
        self.gen_status.configure(text=text)

    # ------------------------------------------------------------------
    # 生成主逻辑
    # ------------------------------------------------------------------
    def generate_barcode(self):
        data = self.data_entry.get().strip()
        if not data:
            self.show_msg("⚠ 请输入要生成的内容")
            return

        # 尺寸解析
        try:
            w = int(self.width_var.get())
            h = int(self.height_var.get())
        except ValueError:
            self.show_msg("⚠ 宽度/高度必须为整数")
            return
        w = max(50, min(w, 2000))
        h = max(50, min(h, 2000))

        # 颜色规范化
        fg = self.normalize_hex(self.fg_hex_var.get(), "#000000")
        bg = self.normalize_hex(self.bg_hex_var.get(), "#FFFFFF")

        code_type = self.barcode_type_var.get()

        try:
            if code_type == "QR":
                img = self.make_qr_image(data, w, h, fg, bg, self.ec_var.get())
            else:
                img = self.make_1d_image(
                    code_type, data, w, h, fg, bg, self.show_text_var.get()
                )
        except Exception as e:
            msg = str(e).strip() or e.__class__.__name__
            self.show_msg(f"✗ 生成失败: {msg}")
            return

        # 预览
        preview = img.copy()
        preview.thumbnail((240, 240), Image.LANCZOS)
        photo = ctk.CTkImage(
            light_image=preview, dark_image=preview,
            size=(preview.width, preview.height)
        )
        self.preview_label.configure(image=photo, text="")
        self.preview_label.image = photo

        # 保存
        save_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG", "*.png")],
            initialfile="barcode.png"
        )
        if save_path:
            try:
                img.convert("RGB").save(save_path, "PNG")
                self.show_msg(f"✓ 已保存: {os.path.basename(save_path)}")
            except Exception as e:
                self.show_msg(f"✗ 保存失败: {e}")
        else:
            self.show_msg("已生成（未保存）")

    @staticmethod
    def normalize_hex(value, default):
        """把用户输入的颜色规范化为 #RRGGBB"""
        v = (value or "").strip()
        if not v:
            return default
        if not v.startswith("#"):
            v = "#" + v
        if len(v) == 7:
            try:
                int(v[1:], 16)
                return v.upper()
            except ValueError:
                return default
        return default

    # ------------------------------------------------------------------
    # 二维码生成（含纠错等级 + 中心图片）
    # ------------------------------------------------------------------
    def make_qr_image(self, data, w, h, fg, bg, ec_level):
        ec_map = {
            "L": qrcode.constants.ERROR_CORRECT_L,
            "M": qrcode.constants.ERROR_CORRECT_M,
            "Q": qrcode.constants.ERROR_CORRECT_Q,
            "H": qrcode.constants.ERROR_CORRECT_H,
        }
        ec = ec_map.get(str(ec_level).upper(), qrcode.constants.ERROR_CORRECT_M)

        size = min(w, h)

        qr = qrcode.QRCode(
            version=None,
            error_correction=ec,
            box_size=10,
            border=4
        )
        qr.add_data(data)
        qr.make(fit=True)

        img = qr.make_image(fill_color=fg, back_color=bg).convert("RGB")

        # 缩放至目标尺寸（二维码必须为正方形）
        if img.size[0] != size:
            img = img.resize((size, size), Image.LANCZOS)

        # 叠加中心图片
        if self.logo_path and os.path.exists(self.logo_path):
            img = self.attach_logo(img, self.logo_path)

        return img

    def attach_logo(self, qr_img, logo_path):
        """把 Logo 贴到二维码中心，并加白色底板提升可识别性"""
        base = qr_img.convert("RGBA")
        size = base.size[0]

        logo = Image.open(logo_path).convert("RGBA")

        # 中心图片最大占二维码宽度的 22%（配合 H 级纠错最稳）
        target = max(8, int(size * 0.22))
        logo.thumbnail((target, target), Image.LANCZOS)

        pad = max(3, size // 80)  # 白色底板留白

        plate_w = logo.size[0] + pad * 2
        plate_h = logo.size[1] + pad * 2
        plate = Image.new("RGBA", (plate_w, plate_h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(plate)
        draw.rounded_rectangle(
            [0, 0, plate_w - 1, plate_h - 1],
            radius=min(pad * 2, plate_w // 2, plate_h // 2),
            fill=(255, 255, 255, 255)
        )

        px = (size - logo.size[0]) // 2
        py = (size - logo.size[1]) // 2

        base.alpha_composite(plate, (px - pad, py - pad))
        base.alpha_composite(logo, (px, py))

        return base.convert("RGB")

    # ------------------------------------------------------------------
    # 一维条形码生成
    # ------------------------------------------------------------------
    def make_1d_image(self, code_type, data, w, h, fg, bg, show_text):
        dpi = 300
        base_opts = {
            "module_width": 0.2,
            "module_height": 15.0,
            "quiet_zone": 6.5,
            "font_size": 10,
            "text_distance": 5.0,
            "dpi": dpi,
            "foreground": fg,
            "background": bg,
            "write_text": bool(show_text),
        }

        def render(**overrides):
            opts = dict(base_opts)
            opts.update(overrides)
            cls = barcode.get_barcode_class(str(code_type).lower())
            obj = cls(data, writer=ImageWriter())
            return obj.render(writer_options=opts)

        # 第一次渲染：探测基准尺寸
        probe = render()
        probe_w, probe_h = probe.size
        if probe_w <= 0 or probe_h <= 0:
            raise ValueError("条码渲染尺寸异常")

        # 根据目标宽度反推模块宽度
        module_width = 0.2 * (w / probe_w)
        module_width = max(0.05, min(module_width, 5.0))

        # 估算文字所占高度
        text_h = 0
        if show_text:
            no_text = render(write_text=False)
            text_h = max(0, probe_h - no_text.size[1])

        # 根据目标高度反推模块高度（单位：毫米）
        bar_target = max(20, h - text_h)
        base_bar_px = 15.0 * dpi / 25.4      # module_height=15mm 对应的像素高度
        module_height = max(2.0, 15.0 * bar_target / base_bar_px)

        img = render(module_width=module_width, module_height=module_height)
        return img.convert("RGB")

    # ------------------------------------------------------------------
    # 识别逻辑
    # ------------------------------------------------------------------
    def select_image(self):
        path = filedialog.askopenfilename(
            title="选择图片",
            filetypes=[("图片", "*.png *.jpg *.jpeg *.bmp *.webp *.gif")]
        )
        if path:
            self.img_path.set(path)
            try:
                img = Image.open(path)
                img.thumbnail((350, 350), Image.LANCZOS)
                photo = ctk.CTkImage(
                    light_image=img, dark_image=img,
                    size=(img.width, img.height)
                )
                self.image_label.configure(image=photo, text="")
                self.image_label.image = photo
            except Exception:
                pass

    def recognize_barcode(self):
        path = self.img_path.get()
        if not path:
            self.result_text.delete("1.0", "end")
            self.result_text.insert("end", "请先选择一张图片")
            return

        try:
            img = Image.open(path)
            decoded_objs = decode(img)

            self.result_text.delete("1.0", "end")
            if decoded_objs:
                for obj in decoded_objs:
                    try:
                        text = obj.data.decode("utf-8")
                    except UnicodeDecodeError:
                        text = obj.data.decode("utf-8", errors="replace")
                    type_name = obj.type
                    self.result_text.insert("end", f"类型: {type_name}\n内容: {text}\n\n")
            else:
                self.result_text.insert("end", "未识别到条码")
        except Exception as e:
            self.result_text.delete("1.0", "end")
            self.result_text.insert("end", f"识别出错: {e}")


if __name__ == "__main__":
    app = MultiBarcodeApp()
    app.mainloop()