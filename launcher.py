import customtkinter as ctk
import subprocess
import os
import sys
import ctypes
import json
import tkinter.messagebox as tkmsg

# 高DPI感知
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except:
    pass

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")
FONT_FAMILY = "Microsoft YaHei UI"

# 【核心修复】区分源码运行和 exe 运行
if getattr(sys, 'frozen', False):
    # 打包成 exe 后，使用 exe 所在的真实目录
    BASE_DIR = os.path.dirname(sys.executable)
else:
    # 源码运行，使用脚本所在的目录
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

SETTINGS_FILE = os.path.join(BASE_DIR, "launcher_settings.json")

# 工具配置（已将 icon 字段及表情全部删除）
TOOLS = [
    {"name": "智能裁剪工具", "desc": "128倍数精确裁剪", 
     "exe_path": r"crop_gui\exe\dist\图片裁剪工具.exe", "py_path": "crop_gui.py"},
    {"name": "二维码生成/识别", "desc": "生成与识别条码", 
     "exe_path": r"qr_tool\exe\dist\二维码条码工具.exe", "py_path": "qr_tool.py"},
    {"name": "Win11 截图工具", "desc": "系统原生截图风格", 
     "exe_path": r"win11_snipping\exe\dist\系统截图工具.exe", "py_path": "win11_snipping.py"},
    {"name": "格式转换工具", "desc": "支持 AVIF 转换", 
     "exe_path": r"format_converter\exe\dist\图片格式转换\图片格式转换.exe", "py_path": "format_converter.py"}
]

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

class LauncherApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("全能工具箱")
        
        self.settings = load_settings()
        default_w = self.settings.get('width', 900)
        default_h = self.settings.get('height', 600)
        
        if 'pos_x' in self.settings and 'pos_y' in self.settings:
            win_x, win_y = self.settings['pos_x'], self.settings['pos_y']
        else:
            screen_w, screen_h = self.winfo_screenwidth(), self.winfo_screenheight()
            win_x = (screen_w - default_w) // 2
            win_y = (screen_h - default_h) // 2

        self.geometry(f"{default_w}x{default_h}+{win_x}+{win_y}")
        self.minsize(700, 500)
        self.resizable(True, True)
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.configure(fg_color=("#f3f3f3", "#202020"))
        self._toast_after_id = None
        self.create_widgets()

    def on_close(self):
        self.settings['width'] = self.winfo_width()
        self.settings['height'] = self.winfo_height()
        self.settings['pos_x'] = self.winfo_x()
        self.settings['pos_y'] = self.winfo_y()
        save_settings(self.settings)
        self.destroy()

    def create_widgets(self):
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=25, pady=20)

        ctk.CTkLabel(main_frame, text="我的工具箱", font=(FONT_FAMILY, 28, "bold")).pack(anchor="w")
        self.status_label = ctk.CTkLabel(main_frame, text="点击下方按钮启动工具", font=(FONT_FAMILY, 14), text_color="gray")
        self.status_label.pack(anchor="w", pady=(5, 20))

        grid_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        grid_frame.pack(fill="both", expand=True)
        
        grid_frame.grid_columnconfigure(0, weight=1)
        grid_frame.grid_columnconfigure(1, weight=1)
        grid_frame.grid_rowconfigure(0, weight=1)
        grid_frame.grid_rowconfigure(1, weight=1)
        grid_frame.grid_rowconfigure(2, weight=1)

        for i, tool in enumerate(TOOLS):
            row = i // 2
            col = i % 2

            card = ctk.CTkFrame(grid_frame, corner_radius=16, fg_color=("#ffffff", "#2b2b2b"), border_width=1, border_color=("#cccccc", "#444444"))
            card.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
            
            card.grid_rowconfigure(0, weight=1)
            card.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(card, text=tool["name"], font=(FONT_FAMILY, 19, "bold")).pack(anchor="w", padx=20, pady=(25, 5))
            ctk.CTkLabel(card, text=tool["desc"], font=(FONT_FAMILY, 13), text_color="gray").pack(anchor="w", padx=20, pady=(0, 20))

            btn = ctk.CTkButton(
                card, 
                text="启动工具", 
                font=(FONT_FAMILY, 13, "bold"),
                height=32,
                corner_radius=8,
                fg_color="#0078D4",
                hover_color="#006CBE",
                command=lambda t=tool: self.launch_tool(t)
            )
            btn.pack(fill="x", padx=20, pady=(0, 20))

        self.toast_label = ctk.CTkLabel(
            self, 
            text="", 
            font=(FONT_FAMILY, 13, "bold"),
            corner_radius=10,
            padx=15,
            pady=10,
            fg_color=("#e6f4ea", "#1e3a2b") 
        )
        self.toast_label.place_forget()

    def show_toast(self, message, success=True):
        if self._toast_after_id:
            self.after_cancel(self._toast_after_id)

        if success:
            text_color = "#00A36C"
            bg_color = ("#e6f4ea", "#1e3a2b")
        else:
            text_color = "#ff3333"
            bg_color = ("#fdecea", "#3a1e1e")

        self.toast_label.configure(text=message, text_color=text_color, fg_color=bg_color)
        self.toast_label.place(relx=0, rely=1, anchor="sw", x=20, y=-20)
        self._toast_after_id = self.after(3000, self.toast_label.place_forget)

    def launch_tool(self, tool):
        self.status_label.configure(text=f"正在尝试启动 {tool['name']}...", text_color="#0078D4")
        self.update_idletasks()

        try:
            # 优先查找相对路径
            exe_path = os.path.join(BASE_DIR, tool["exe_path"])
            
            # 如果没有找到，就在根目录下找同名exe
            if not os.path.exists(exe_path):
                exe_path = os.path.join(BASE_DIR, os.path.basename(tool["exe_path"]))

            # 如果还找不到，就递归查找子文件夹（防止别人改结构）
            if not os.path.exists(exe_path):
                for root, dirs, files in os.walk(BASE_DIR):
                    if os.path.basename(tool["exe_path"]) in files:
                        exe_path = os.path.join(root, os.path.basename(tool["exe_path"]))
                        break

            if os.path.exists(exe_path):
                cwd = os.path.dirname(exe_path)
                subprocess.Popen([exe_path], cwd=cwd)
                self.status_label.configure(text=f"{tool['name']} 已启动", text_color="#00A36C")
                self.show_toast(f"启动成功: {tool['name']}", success=True)
                return

            # 如果只有Python源码，运行源码
            py_path = os.path.join(BASE_DIR, tool["py_path"])
            if os.path.exists(py_path):
                subprocess.Popen([sys.executable, py_path])
                self.status_label.configure(text=f"{tool['name']} 已启动(源码)", text_color="#00A36C")
                self.show_toast(f"启动成功: {tool['name']}", success=True)
                return

            self.status_label.configure(text="启动失败：找不到文件", text_color="red")
            self.show_toast(f"启动失败: 找不到 {tool['exe_path']}", success=False)

        except Exception as e:
            import traceback
            traceback.print_exc()
            self.status_label.configure(text="启动失败", text_color="red")
            self.show_toast(f"启动失败: {str(e)}", success=False)

if __name__ == "__main__":
    app = LauncherApp()
    app.mainloop()