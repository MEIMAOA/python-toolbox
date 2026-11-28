import customtkinter as ctk
from tkinter import filedialog  # 移除 messagebox，改用自绘弹窗
from PIL import Image
import os
import json
import ctypes
import threading
import pillow_avif # 支持AVIF

# 高DPI感知
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except:
    pass

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")
FONT_FAMILY = "Microsoft YaHei UI"

SETTINGS_FILE = "converter_settings.json"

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

# ===== 自绘提示框（风格统一） =====
class CustomDialog(ctk.CTkToplevel):
    def __init__(self, master, title, message, msg_type="info"):
        super().__init__(master)
        self.title("")
        self.geometry("380x220")
        self.resizable(False, False)
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        
        bg = ("#ffffff", "#2b2b2b")
        fg = ("#111111", "#ffffff")
        border = ("#cccccc", "#444444")

        self.configure(fg_color=bg, corner_radius=12, border_width=1, border_color=border)

        # 头部
        header = ctk.CTkFrame(self, fg_color="transparent", height=40)
        header.pack(fill="x", padx=15, pady=(10, 0))

        if msg_type == "warning":
            icon_color, icon_text = "#FFA500", "⚠"
        elif msg_type == "error":
            icon_color, icon_text = "#ff3333", "✕"
        else:
            icon_color, icon_text = "#0078D4", "ℹ"

        ctk.CTkLabel(header, text=icon_text, font=(FONT_FAMILY, 20, "bold"), text_color=icon_color).pack(side="left")
        ctk.CTkLabel(header, text=title, font=(FONT_FAMILY, 16, "bold"), text_color=fg).pack(side="left", padx=10)
        
        close_btn = ctk.CTkButton(header, text="✕", width=25, height=25, fg_color="transparent", hover_color=("#e0e0e0", "#404040"), text_color=fg, font=(FONT_FAMILY, 12), command=self.destroy)
        close_btn.pack(side="right")

        # 内容
        body = ctk.CTkLabel(self, text=message, font=(FONT_FAMILY, 14), text_color=fg, wraplength=320, justify="left")
        body.pack(padx=20, pady=20, expand=True, fill="both", anchor="w")

        # 按钮
        ok_btn = ctk.CTkButton(self, text="确定", font=(FONT_FAMILY, 14, "bold"), height=36, corner_radius=8, fg_color="#0078D4", hover_color="#006CBE", command=self.destroy)
        ok_btn.pack(pady=(0, 15))

        # 居中与动画
        self.withdraw()
        self.update_idletasks()
        x = master.winfo_rootx() + (master.winfo_width() // 2) - 190
        y = master.winfo_rooty() + (master.winfo_height() // 2) - 110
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

# ===== 主程序 =====
class FormatConverterApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("图片格式转换工具 (支持AVIF)")
        self.settings = load_settings()
        default_w = self.settings.get('width', 620)
        default_h = self.settings.get('height', 600)
        
        if 'pos_x' in self.settings and 'pos_y' in self.settings:
            win_x, win_y = self.settings['pos_x'], self.settings['pos_y']
        else:
            screen_w, screen_h = self.winfo_screenwidth(), self.winfo_screenheight()
            win_x = (screen_w - default_w) // 2
            win_y = (screen_h - default_h) // 2

        self.geometry(f"{default_w}x{default_h}+{win_x}+{win_y}")
        self.minsize(500, 450)
        self.resizable(True, True)
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.configure(fg_color=("#f3f3f3", "#202020"))

        self.files = []
        self.target_format = ctk.StringVar(value="PNG")

        self.create_widgets()
        self.attributes("-alpha", 0.0)
        self.after(20, self.fade_in)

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

    def create_widgets(self):
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=15)

        ctk.CTkLabel(main_frame, text="图片格式转换", font=(FONT_FAMILY, 22, "bold")).pack(anchor="w", pady=(0, 5))
        ctk.CTkLabel(main_frame, text="支持批量将 AVIF 转为 PNG/JPG 等", font=(FONT_FAMILY, 12), text_color="gray").pack(anchor="w", pady=(0, 15))

        card1 = ctk.CTkFrame(main_frame, corner_radius=12, fg_color=("#f3f3f3", "#202020"))
        card1.pack(fill="x", pady=(0, 12))
        btn_frame = ctk.CTkFrame(card1, fg_color="transparent")
        btn_frame.pack(fill="x", padx=15, pady=15)
        ctk.CTkButton(btn_frame, text="选择图片", font=(FONT_FAMILY, 13), command=self.select_files).pack(side="left", padx=(0, 10))
        ctk.CTkButton(btn_frame, text="选择文件夹", font=(FONT_FAMILY, 13), command=self.select_folder).pack(side="left")
        self.file_listbox = ctk.CTkTextbox(card1, height=150, font=(FONT_FAMILY, 12), wrap="none")
        self.file_listbox.pack(fill="x", padx=15, pady=(0, 15))

        card2 = ctk.CTkFrame(main_frame, corner_radius=12, fg_color=("#f3f3f3", "#202020"))
        card2.pack(fill="x", pady=(0, 12))
        settings_frame = ctk.CTkFrame(card2, fg_color="transparent")
        settings_frame.pack(fill="x", padx=15, pady=10)
        ctk.CTkLabel(settings_frame, text="目标格式:", font=(FONT_FAMILY, 13)).pack(side="left")
        self.format_menu = ctk.CTkOptionMenu(settings_frame, values=["PNG", "JPG", "BMP", "WEBP", "TIFF"], variable=self.target_format, font=(FONT_FAMILY, 12), width=100)
        self.format_menu.pack(side="left", padx=10)

        card3 = ctk.CTkFrame(main_frame, corner_radius=12, fg_color=("#f3f3f3", "#202020"))
        card3.pack(fill="x", pady=(0, 12))
        self.progressbar = ctk.CTkProgressBar(card3, height=6, corner_radius=3)
        self.progressbar.pack(fill="x", padx=15, pady=(15, 5))
        self.progressbar.set(0)
        self.status_label = ctk.CTkLabel(card3, text="就绪，等待操作...", font=(FONT_FAMILY, 12), text_color="gray")
        self.status_label.pack(anchor="w", padx=15, pady=(0, 10))

        self.convert_btn = ctk.CTkButton(main_frame, text="开始转换", font=(FONT_FAMILY, 15, "bold"), height=44, corner_radius=8, fg_color="#0078D4", hover_color="#006CBE", command=self.start_conversion)
        self.convert_btn.pack(fill="x")

    def select_files(self):
        paths = filedialog.askopenfilenames(title="选择图片", filetypes=[("图片文件", "*.png *.jpg *.jpeg *.bmp *.webp *.tiff *.avif")])
        if paths:
            for p in paths:
                if p not in self.files:
                    self.files.append(p)
            self.refresh_list()

    def select_folder(self):
        folder = filedialog.askdirectory(title="选择文件夹")
        if folder:
            for root, dirs, files in os.walk(folder):
                for f in files:
                    if f.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.webp', '.tiff', '.avif')):
                        path = os.path.join(root, f)
                        if path not in self.files:
                            self.files.append(path)
            self.refresh_list()

    def refresh_list(self):
        self.file_listbox.delete("1.0", "end")
        for i, f in enumerate(self.files):
            self.file_listbox.insert("end", f"{i+1}. {os.path.basename(f)}\n")

    def start_conversion(self):
        if not self.files:
            CustomDialog(self, "警告", "请先选择图片文件。", msg_type="warning")
            return
        self.convert_btn.configure(state="disabled", text="转换中...")
        self.progressbar.set(0)
        threading.Thread(target=self.convert_thread, daemon=True).start()

    def convert_thread(self):
        target = self.target_format.get().lower()
        quality = 100 # 固定100质量
        total = len(self.files)
        success = 0
        errors = []
        for idx, src_path in enumerate(self.files):
            try:
                img = Image.open(src_path)
                if target in ['jpg', 'jpeg']:
                    if img.mode in ('RGBA', 'LA', 'P'):
                        img = img.convert('RGB')
                elif target == 'bmp':
                    if img.mode != 'RGB':
                        img = img.convert('RGB')
                elif target == 'png':
                    if img.mode != 'RGBA':
                        img = img.convert('RGBA')
                elif target == 'webp':
                    if img.mode not in ('RGB', 'RGBA'):
                        img = img.convert('RGBA')
                elif target == 'tiff':
                    if img.mode not in ('RGB', 'RGBA'):
                        img = img.convert('RGB')
                
                base_name, _ = os.path.splitext(src_path)
                out_path = f"{base_name}.{target}"
                
                if target in ['jpg', 'jpeg', 'webp']:
                    img.save(out_path, target.upper(), quality=quality)
                else:
                    img.save(out_path, target.upper())
                
                success += 1
            except Exception as e:
                errors.append(f"{src_path}: {str(e)}")
            
            progress = (idx + 1) / total
            self.after(0, lambda p=progress: self.progressbar.set(p))
            self.after(0, lambda s=src_path, i=idx: self.status_label.configure(text=f"正在转换: {os.path.basename(s)} ({i+1}/{total})"))

        msg = f"转换完成！\n成功：{success} 个，失败：{len(errors)} 个"
        if errors:
            msg += "\n\n错误详情：\n" + "\n".join(errors[:5])
        self.after(0, lambda: self.status_label.configure(text="转换完成", text_color="#00A36C"))
        self.after(0, lambda: CustomDialog(self, "完成", msg, msg_type="info"))
        self.after(0, lambda: self.convert_btn.configure(state="normal", text="开始转换"))
        self.after(0, lambda: self.progressbar.set(1))

if __name__ == "__main__":
    app = FormatConverterApp()
    app.mainloop()