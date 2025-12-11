import tkinter as tk
from tkinter import font
from random import SystemRandom
import math
import sys
import time

# --- 🎨 配置常量 ---
CONFIG = {
    'bg_color': '#1E1E1E',  # 窗口背景色 (深灰)
    'transparent_key': '#00FF00',  # 去背专用色 (酸橙绿)
    'font_family': 'Consolas',
    'font_scale_h': 0.70,
    'font_scale_w': 0.45,
    'min_size': (140, 90),
    'refresh_ms': 2500,
    'resize_zone': 20,
    'jitter': 5,
    'corner_radius': 25
}

COLORS_HEX = ['#E06C75', '#E5C07B', '#98C379']


# --- 🛠️ 辅助工具类 ---
class ColorUtils:
    @staticmethod
    def hex_to_rgb(hex_val):
        hex_val = hex_val.lstrip('#')
        return tuple(int(hex_val[i:i + 2], 16) for i in (0, 2, 4))

    @staticmethod
    def rgb_to_hex(rgb_tuple):
        return '#%02x%02x%02x' % tuple(map(int, rgb_tuple))

    @staticmethod
    def interpolate(start_rgb, end_rgb, progress):
        return tuple(
            start_rgb[i] + (end_rgb[i] - start_rgb[i]) * progress
            for i in range(3)
        )


# --- 主程序 ---
class RNGApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title('RNG Focus')
        self.root.geometry(f"{CONFIG['min_size'][0]}x{CONFIG['min_size'][1]}+100+100")

        # --- 窗口设置 ---
        self.root.overrideredirect(True)
        self.root.config(bg=CONFIG['transparent_key'])

        # ✅ 1. 恢复置顶
        self.root.wm_attributes("-topmost", 1)

        # Windows 透明去背设置
        try:
            self.root.wm_attributes("-transparentcolor", CONFIG['transparent_key'])
        except tk.TclError:
            pass

        # 核心变量
        self.is_auto = tk.BooleanVar(value=True)
        self.timer_id = None
        self.rng = SystemRandom()
        self.last_click_time = 0
        self.base_font_size = 10
        self._drag_data = {"x": 0, "y": 0, "active": False}
        self.color_anim_id = None

        # ✅ 2. 预先生成第一个数字和颜色 (解决白色闪烁问题的关键)
        # 在界面绘制前，先算好要显示什么，而不是先显示"RNG"再改
        self.current_num_val = self.rng.randint(1, 99)
        self.initial_hex_color = self.get_color_for_value(self.current_num_val)
        self.current_rgb = ColorUtils.hex_to_rgb(self.initial_hex_color)

        self._setup_ui()
        self._setup_events()
        self._setup_menu()

        # 启动计时器 (不再立即刷新，因为我们已经有初始值了)
        self.reset_timer()
        self.root.mainloop()

    def get_color_for_value(self, val):
        """根据数值获取目标颜色"""
        if val <= 33:
            return COLORS_HEX[0]
        elif val <= 66:
            return COLORS_HEX[1]
        else:
            return COLORS_HEX[2]

    def _setup_ui(self):
        self.canvas = tk.Canvas(
            self.root,
            bg=CONFIG['transparent_key'],
            highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True)

        self.font_style = font.Font(family=CONFIG['font_family'], size=10, weight='bold')

        # 绘制背景
        self.bg_rect_id = self.round_rectangle(0, 0, 10, 10, radius=CONFIG['corner_radius'], fill=CONFIG['bg_color'])

        # ✅ 3. 创建文字时直接使用预生成的数字和颜色
        # 这样窗口一出来就是彩色的数字，不会出现白色的 "RNG"
        self.text_id = self.canvas.create_text(
            5, 5,
            text=str(self.current_num_val),
            font=self.font_style,
            fill=self.initial_hex_color
        )

    def _setup_events(self):
        self.canvas.bind('<Button-3>', self.show_context_menu)
        self.canvas.bind('<ButtonPress-1>', self.on_press)
        self.canvas.bind('<B1-Motion>', self.on_motion)
        self.canvas.bind('<ButtonRelease-1>', self.on_release)
        self.canvas.bind('<Motion>', self.update_cursor)
        self.root.bind('<Configure>', self.on_resize_redraw)

    def _setup_menu(self):
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_checkbutton(label="Auto Refresh", variable=self.is_auto, command=self.toggle_timer)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Exit", command=self.quit_app)

    # --- 绘图逻辑 ---
    def round_rectangle(self, x1, y1, x2, y2, radius=25, **kwargs):
        points = [x1 + radius, y1, x2 - radius, y1, x2, y1, x2, y1 + radius, x2, y2 - radius, x2, y2, x2 - radius, y2,
                  x1 + radius, y2, x1, y2, x1, y2 - radius, x1, y1 + radius, x1, y1]
        return self.canvas.create_polygon(points, **kwargs, smooth=True)

    def on_resize_redraw(self, event=None):
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        self.canvas.delete(self.bg_rect_id)
        self.bg_rect_id = self.round_rectangle(0, 0, w, h, radius=CONFIG['corner_radius'], fill=CONFIG['bg_color'])
        self.canvas.tag_lower(self.bg_rect_id)
        self.base_font_size = max(10, self.calc_font_size(w, h))
        self.font_style.configure(size=self.base_font_size)
        self.canvas.coords(self.text_id, w / 2, h / 2)

    # --- 动画逻辑 ---
    def trigger_jelly_bounce(self):
        sequence = [(0.85, 80), (1.05, 100), (0.98, 80), (1.00, 80)]
        self.run_bounce_step(sequence, 0)

    def run_bounce_step(self, sequence, step_index):
        if step_index >= len(sequence): return
        scale, duration = sequence[step_index]
        target_size = int(self.base_font_size * scale)
        if target_size > 0: self.font_style.configure(size=target_size)
        self.root.after(duration, lambda: self.run_bounce_step(sequence, step_index + 1))

    def fade_to_color(self, target_hex_color, duration_ms=300, steps=20):
        if self.color_anim_id: self.root.after_cancel(self.color_anim_id)
        start_rgb = self.current_rgb
        target_rgb = ColorUtils.hex_to_rgb(target_hex_color)
        step_delay = duration_ms // steps
        self.run_color_step(start_rgb, target_rgb, 0, steps, step_delay)

    def run_color_step(self, start_rgb, target_rgb, step_count, total_steps, delay):
        progress = step_count / total_steps
        current_frame_rgb = ColorUtils.interpolate(start_rgb, target_rgb, progress)
        current_hex = ColorUtils.rgb_to_hex(current_frame_rgb)
        self.canvas.itemconfig(self.text_id, fill=current_hex)
        self.current_rgb = current_frame_rgb
        if step_count < total_steps:
            self.color_anim_id = self.root.after(delay,
                                                 lambda: self.run_color_step(start_rgb, target_rgb, step_count + 1,
                                                                             total_steps, delay))
        else:
            self.color_anim_id = None

    # --- 核心逻辑 ---
    def generate_number(self):
        val = self.rng.randint(1, 99)
        self.current_num_val = val
        self.canvas.itemconfig(self.text_id, text=str(val))
        target_hex = self.get_color_for_value(val)
        self.fade_to_color(target_hex)

    def update_logic(self):
        self.generate_number()
        self.reset_timer()

    def reset_timer(self):
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None
        if self.is_auto.get():
            self.timer_id = self.root.after(CONFIG['refresh_ms'], self.update_logic)

    def toggle_timer(self):
        if self.is_auto.get():
            self.update_logic()
        else:
            if self.timer_id: self.root.after_cancel(self.timer_id)

    # --- 交互逻辑 ---
    def is_in_resize_zone(self, event):
        w, h = self.root.winfo_width(), self.root.winfo_height()
        return (w - CONFIG['resize_zone'] <= event.x <= w) and (h - CONFIG['resize_zone'] <= event.y <= h)

    def update_cursor(self, event):
        self.root.config(cursor="size_nw_se" if self.is_in_resize_zone(event) else "arrow")

    def on_press(self, event):
        self._drag_data.update({
            "x": event.x_root, "y": event.y_root,
            "wx": self.root.winfo_x(), "wy": self.root.winfo_y(),
            "ww": self.root.winfo_width(), "wh": self.root.winfo_height(),
            "active": False,
            "mode": "resize" if self.is_in_resize_zone(event) else "move"
        })

    def on_motion(self, event):
        dx = event.x_root - self._drag_data["x"]
        dy = event.y_root - self._drag_data["y"]
        if not self._drag_data["active"]:
            if math.hypot(dx, dy) < CONFIG['jitter']: return
            self._drag_data["active"] = True
        if self._drag_data["mode"] == "resize":
            new_w = max(CONFIG['min_size'][0], self._drag_data["ww"] + dx)
            new_h = max(CONFIG['min_size'][1], self._drag_data["wh"] + dy)
            self.root.geometry(f"{new_w}x{new_h}")
        elif self._drag_data["mode"] == "move":
            self.root.geometry(f"+{self._drag_data['wx'] + dx}+{self._drag_data['wy'] + dy}")

    def on_release(self, event):
        if self._drag_data["active"]:
            self._drag_data["active"] = False
            self.on_resize_redraw()
            return
        current_time = time.time()
        if current_time - self.last_click_time < 0.2: return
        self.last_click_time = current_time

        # 弹跳 + 刷新
        self.trigger_jelly_bounce()
        self.root.after(80, self.update_logic)

    def calc_font_size(self, w, h):
        size_by_h = int(h * CONFIG['font_scale_h'])
        size_by_w = int(w * CONFIG['font_scale_w'])
        return min(size_by_h, size_by_w)

    def show_context_menu(self, event):
        self.context_menu.tk_popup(event.x_root, event.y_root)

    def quit_app(self):
        if self.timer_id: self.root.after_cancel(self.timer_id)
        if self.color_anim_id: self.root.after_cancel(self.color_anim_id)
        self.root.destroy()
        sys.exit()


if __name__ == '__main__':
    RNGApp()