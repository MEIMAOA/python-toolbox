import subprocess
import sys
import os

def launch_system_snipping():
    # 获取当前 Windows 版本号，判断是 Win11 (build 22000+) 还是 Win10
    win_version = sys.getwindowsversion().build
    
    try:
        if win_version >= 22000:
            # Windows 11: 直接拉起原生"截图工具"程序（带有主界面的那个）
            subprocess.Popen("snippingtool.exe")
        else:
            # Windows 10: 拉起原生"截图和草图"程序
            subprocess.Popen("screenSketch.exe")
    except FileNotFoundError:
        # 万一系统精简了这两个程序，直接使用系统快捷键强行触发
        # 使用 ctypes 模拟按下 Win+Shift+S（这是系统最底层的截图热键）
        import ctypes
        ctypes.windll.user32.keybd_event(0x5B, 0, 0, 0) # Win
        ctypes.windll.user32.keybd_event(0x10, 0, 0, 0) # Shift
        ctypes.windll.user32.keybd_event(0x53, 0, 0, 0) # S
        ctypes.windll.user32.keybd_event(0x53, 0, 2, 0) # Release S
        ctypes.windll.user32.keybd_event(0x10, 0, 2, 0) # Release Shift
        ctypes.windll.user32.keybd_event(0x5B, 0, 2, 0) # Release Win

if __name__ == "__main__":
    launch_system_snipping()