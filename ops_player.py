#!/usr/bin/env python3
"""global mouse/keyboard record & playback with red cursor indicator"""
import json, sys, time, argparse
from datetime import datetime

try:
    import win32api, win32con, win32gui
except ImportError:
    print("pip install pywin32")
    sys.exit(1)

try:
    from pynput import mouse, keyboard
except ImportError:
    print("pip install pynput")
    sys.exit(1)

try:
    import tkinter as tk
except ImportError:
    # 内置简单指示器
    tk = None


class Recorder:
    def __init__(self, out):
        self.out = out
        self.ops = []
        self.start = 0
        self.last_time = 0
        self.rec = True
        self.dragging = False
        self.drag_start = None
        self.last_click_time = 0
        self.last_click_pos = None

    def get_mouse_pos(self):
        return win32api.GetCursorPos()

    def run(self, dur=0):
        self.start = time.time()
        self.last_time = self.start

        print("\n=== RECORDING ===")
        print("ESC to stop, drag>=10px\n")

        ml = mouse.Listener(on_click=self.on_click, on_scroll=self.on_scroll, on_move=self.on_move)
        kl = keyboard.Listener(on_press=self.on_press, on_release=self.on_release)
        ml.start(); kl.start()

        try:
            if dur > 0: time.sleep(dur)
            else:
                while self.rec: time.sleep(0.05)
        except: pass

        self.rec = False
        ml.stop(); kl.stop()
        self.save()

    def add_op(self, action, **kwargs):
        now = time.time()
        ts = now - self.start
        dt = now - self.last_time
        self.last_time = now
        op = {"action": action, "dt": round(dt, 3), "ts": round(ts, 3)}
        op.update(kwargs)
        self.ops.append(op)
        return op

    def on_move(self, x, y):
        if not self.dragging: return
        if self.drag_start:
            import math
            dist = math.hypot(x - self.drag_start[0], y - self.drag_start[1])
            if dist > 10:
                self.add_op('drag_to', x=x, y=y)

    def on_click(self, x, y, btn, pressed):
        mx, my = self.get_mouse_pos()
        b = "left" if str(btn)=="Button.left" else "right"

        if pressed:
            self.dragging = True
            self.drag_start = (mx, my)
        else:
            if self.dragging and self.drag_start:
                import math
                dist = math.hypot(mx - self.drag_start[0], my - self.drag_start[1])

                # 判断双击：时间<300ms 且 距离<10px
                now = time.time()
                if (now - self.last_click_time) < 0.3 and self.last_click_pos:
                    dist2 = math.hypot(mx - self.last_click_pos[0], my - self.last_click_pos[1])
                    if dist2 < 10:
                        # 双击！
                        # 修改最后一次点击为双击
                        if self.ops and self.ops[-1]['action'] == 'click':
                            self.ops[-1]['action'] = 'dblclick'
                            print(f"[dblclick] {b} ({mx},{my})")
                        else:
                            op = self.add_op('dblclick', x=mx, y=my, button=b)
                            print(f"[dblclick] {b} ({mx},{my})")
                        self.last_click_time = 0
                        self.last_click_pos = None
                        self.dragging = False
                        self.drag_start = None
                        return

                if dist > 10:  # 拖动
                    self.add_op('drag', x1=self.drag_start[0], y1=self.drag_start[1], x2=mx, y2=my, button=b)
                    print(f"[drag] {b} ({self.drag_start[0]},{self.drag_start[1]}) -> ({mx},{my})")
                else:  # 点击
                    op = self.add_op('click', x=mx, y=my, button=b)
                    print(f"[click] {b} ({mx},{my})")
                    # 记录点击时间和位置，用于检测双击
                    self.last_click_time = now
                    self.last_click_pos = (mx, my)

            self.dragging = False
            self.drag_start = None

    def on_scroll(self, x, y, dx, dy):
        mx, my = self.get_mouse_pos()
        # 向上滚dy>0，向下dy<0
        if dy > 0:
            self.add_op('scroll_up', x=mx, y=my, clicks=dy)
            print(f"[scroll_up] ({dx},{dy}) at ({mx},{my})")
        elif dy < 0:
            self.add_op('scroll_down', x=mx, y=my, clicks=-dy)
            print(f"[scroll_down] ({dx},{dy}) at ({mx},{my})")

    def on_press(self, key):
        try: k = key.char
        except: k = str(key)
        if k == '\x1b': self.rec = False
        else: self.add_op('key_down', key=k); print(f"[key] {k}")

    def on_release(self, key): pass

    def save(self):
        if not self.ops: print("No ops"); return
        try:
            user32 = __import__('ctypes').windll.user32
            cx = user32.GetSystemMetrics(0)
            cy = user32.GetSystemMetrics(1)
            monitors = [[0,0,cx,cy]]
        except:
            cx, cy, monitors = 1920, 1080, [[0,0,1920,1080]]

        d = {"ops": self.ops, "time": datetime.now().isoformat(),
             "monitors": monitors,
             "screen": [cx, cy],
             "click_count": sum(1 for o in self.ops if o['action']=='click'),
             "key_count": sum(1 for o in self.ops if o['action']=='key_down')}
        with open(self.out, 'w') as f: json.dump(d, f, indent=2)
        print(f"\nDONE: {len(self.ops)} -> {self.out}")


class Indicator:
    """红点位置指示器"""
    def __init__(self):
        self.root = None
        if not tk: return

        try:
            self.root = tk.Tk()
            self.root.overrideredirect(True)
            self.root.attributes("-topmost", True)
            self.root.attributes("-alpha", 0.9)

            # 红色圆点 + 外圈
            self.canvas = tk.Canvas(self.root, width=60, height=60, bg='systemTransparent', highlightthickness=0)
            self.canvas.pack()
            # 外圈（白色）
            self.canvas.create_oval(5, 5, 55, 55, fill='', outline='white', width=4)
            # 内圈（红色实心）
            self.canvas.create_oval(12, 12, 48, 48, fill='#FF0033', outline='#CC0022', width=2)
            # 中心点（黄色）
            self.canvas.create_oval(26, 26, 34, 34, fill='yellow')

            self.root.withdraw()
        except: self.root = None

    def show(self, x, y):
        if not self.root: return
        try:
            self.root.geometry(f'60x60+{x-30}+{y-30}')
            self.root.deiconify()
            self.root.update()
        except: pass

    def hide(self):
        if not self.root: return
        try: self.root.withdraw()
        except: pass

    def close(self):
        if not self.root: return
        try: self.root.destroy()
        except: pass


class Player:
    def __init__(self, inp):
        self.inp = inp
        self.ops = []
        self.screen = [1920, 1080]
        self.indicator = Indicator() if tk else None

    def load(self):
        with open(self.inp) as f:
            d = json.load(f)
        self.ops = d.get('ops', [])
        self.screen = d.get('screen', [1920,1080])
        print(f"LOAD: {len(self.ops)} ops")
        return self.ops

    def run(self, spd=1, rep=1):
        if not self.ops: self.load()
        print(f"PLAY: speed={spd}x repeat={rep}")

        try:
            for r in range(rep):
                if rep > 1: print(f"--- Round {r+1}/{rep} ---")
                for i,op in enumerate(self.ops):
                    dt = op.get('dt', 0) / spd
                    if dt > 0.001: time.sleep(dt)

                    a = op.get('action', '')
                    if a == 'click':
                        self.click(op)
                    elif a == 'dblclick':
                        self.dblclick(op)
                    elif a == 'drag':
                        self.drag(op)
                    elif a == 'scroll_up':
                        self.scroll_up(op)
                    elif a == 'scroll_down':
                        self.scroll_down(op)
                    elif a == 'key_down':
                        self.key(op)
                    elif a == 'scroll':
                        pass

                    # 进度
                    bar = '='*min(30,int(30*i/max(1,len(self.ops)))) if self.ops else ''
                    xy = f" ({op.get('x',0)},{op.get('y',0)})" if 'x' in op else ""
                    print(f"\r[{bar}>] {a}{xy}", end='', flush=True)

            print("\n DONE")
        finally:
            if self.indicator:
                self.indicator.close()

    def click(self, op):
        x,y = op.get('x',0), op.get('y',0)
        b = op.get('button','left')

        # 显示红点
        if self.indicator:
            self.indicator.show(x, y)
            time.sleep(0.3)  # 停留显示

        # 移动并点击
        win32api.SetCursorPos((x,y)); time.sleep(0.02)

        if b == 'left':
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
            time.sleep(0.02)
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
        else:
            win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
            time.sleep(0.02)
            win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)

        # 隐藏红点
        if self.indicator:
            self.indicator.hide()

    def dblclick(self, op):
        """双击"""
        x,y = op.get('x',0), op.get('y',0)

        if self.indicator:
            self.indicator.show(x, y)
            time.sleep(0.3)

        win32api.SetCursorPos((x,y)); time.sleep(0.02)

        # 两次快速点击
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        time.sleep(0.02)
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
        time.sleep(0.05)
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        time.sleep(0.02)
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)

        if self.indicator:
            self.indicator.hide()

    def scroll_up(self, op):
        x,y = op.get('x',0), op.get('y',0)
        clicks = op.get('clicks', 1)

        # 先移动到滚动位置
        if x > 0 or y > 0:
            win32api.SetCursorPos((x,y))
            time.sleep(0.05)

        # 先点击聚焦到目标位置（点击一次）
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        time.sleep(0.02)
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
        time.sleep(0.05)

        # 滚动
        for _ in range(clicks):
            win32api.mouse_event(0x0800, 0, 0, 120, 0)  # WM_VSCROLL, SB_LINEUP
            time.sleep(0.1)

    def scroll_down(self, op):
        x,y = op.get('x',0), op.get('y',0)
        clicks = op.get('clicks', 1)

        # 先移动到滚动位置
        if x > 0 or y > 0:
            win32api.SetCursorPos((x,y))
            time.sleep(0.05)

        # 点击聚焦
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        time.sleep(0.02)
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
        time.sleep(0.05)

        # 滚动
        for _ in range(clicks):
            win32api.mouse_event(0x0800, 0, 0, -120, 0)  # SB_LINEDOWN
            time.sleep(0.1)

    def drag(self, op):
        x1,y1 = op.get('x1',0), op.get('y1',0)
        x2,y2 = op.get('x2',0), op.get('y2',0)
        b = op.get('button','left')

        # 显示红点起点
        if self.indicator:
            self.indicator.show(x1, y1)
            time.sleep(0.2)

        # 按下
        win32api.SetCursorPos((x1,y1)); time.sleep(0.02)
        if b == 'left':
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        else:
            win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
        time.sleep(0.05)

        # 移动到终点（分步骤移动）
        steps = max(1, int(((x2-x1)**2 + (y2-y1)**2)**0.5 / 30))
        for i in range(steps+1):
            t = i / steps
            nx = int(x1 + (x2-x1) * t)
            ny = int(y1 + (y2-y1) * t)
            win32api.SetCursorPos((nx, ny))
            time.sleep(0.01)

        time.sleep(0.02)

        # 释放
        if b == 'left':
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
        else:
            win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)

        # 显示红点终点
        if self.indicator:
            self.indicator.show(x2, y2)
            time.sleep(0.15)

        if self.indicator:
            self.indicator.hide()

        # 显示红点终点
        if self.indicator:
            self.indicator.show(x2, y2)
            time.sleep(0.15)

        # 释放
        if b == 'left':
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
        else:
            win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)

        if self.indicator:
            self.indicator.hide()

    def key(self, op):
        k = op.get('key','')
        if not k: return

        vk = 0
        special = {'Key.enter':13,'Key.tab':9,'Key.escape':27,'Key.backspace':8,
                  'Key.delete':46,'Key.ctrl':17,'Key.shift':16,'Key.alt':18,
                  'Key.space':32,'Key.up':38,'Key.down':40,'Key.left':37,'Key.right':39}
        if k in special:
            vk = special[k]
        elif len(k) == 1:
            vk = win32api.VkKeyScan(k)
            vk = (vk & 0xFF) if vk != -1 else ord(k)

        if vk:
            win32api.keybd_event(vk, 0, 0, 0)
            time.sleep(0.02)
            win32api.keybd_event(vk, 0, 2, 0)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('-R','--record',action='store_true',dest='record')
    p.add_argument('-P','--play',action='store_true',dest='play')
    p.add_argument('-o','--output',dest='output')
    p.add_argument('-i','--input',dest='input')
    p.add_argument('-s',type=float,default=1,dest='speed')
    p.add_argument('-r',type=int,default=1,dest='repeat')
    p.add_argument('-t',type=int,default=0,dest='duration')
    p.add_argument('--no-indicator',action='store_true',help='disable red dot indicator')
    a = p.parse_args()

    if a.record:
        out = a.output or f"ops_{datetime.now():%Y%m%d%H%M%S}.json"
        Recorder(out).run(a.duration)
    elif a.play:
        if not a.input: print("-i FILE"); sys.exit(1)
        p = Player(a.input)
        if getattr(a, 'no_indicator', False): p.indicator = None
        p.run(a.speed, a.repeat)
    else:
        p.print_help()


if __name__ == '__main__': main()