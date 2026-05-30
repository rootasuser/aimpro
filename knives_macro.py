"""
Knives Out - Pure Recoil Compensation
For authorized penetration testing only
"""

import ctypes
import time
import random
import win32gui
import win32api
import win32con
from collections import deque

# ============================================================
# CONFIGURATION
# ============================================================

# Adjust these values while testing
RECOIL_Y_PER_SHOT = 3      # Pixels down per shot (increase if aim still goes up)
RECOIL_X_PER_SHOT =  1.0   # Random horizontal jitter
PULL_DOWN_FRAMERATE = 500   # Hz - how fast to pull down when holding click
BURST_RESET_TIME = 0.15       # Seconds - reset bullet counter after this pause

# ============================================================
# INPUT INJECTION
# ============================================================

def move_mouse(dx, dy):
    """SendInput relative mouse movement"""
    dx = int(dx)
    dy = int(dy)
    
    PUL = ctypes.POINTER(ctypes.c_ulong)
    
    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", ctypes.c_long),
            ("dy", ctypes.c_long),
            ("mouseData", ctypes.c_ulong),
            ("dwFlags", ctypes.c_ulong),
            ("time", ctypes.c_ulong),
            ("dwExtraInfo", PUL)
        ]
    
    class INPUT(ctypes.Structure):
        _fields_ = [
            ("type", ctypes.c_ulong),
            ("mi", MOUSEINPUT)
        ]
    
    inp = INPUT(0)
    inp.mi = MOUSEINPUT(dx, dy, 0, 0x0001, 0, None)
    ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))


# ============================================================
# RECOIL COMPENSATOR - SIMPLIFIED
# ============================================================

class RecoilControl:
    def __init__(self):
        self.bullet_count = 0
        self.last_shot_time = 0
        self.mouse_was_down = False
    
    def update(self):
        """Call this every frame. Returns True if compensation was applied."""
        mouse_down = win32api.GetAsyncKeyState(win32con.VK_LBUTTON) & 0x8000 != 0
        
        if mouse_down:
            now = time.time()
            
            # Detect NEW shot (mouse went from up to down)
            if not self.mouse_was_down:
                self.bullet_count += 1
                self.last_shot_time = now
                
                # Apply recoil compensation for this shot
                move_y = RECOIL_Y_PER_SHOT
                move_x = random.uniform(-RECOIL_X_PER_SHOT, RECOIL_X_PER_SHOT)
                
                move_mouse(move_x, move_y)
                print(f"  [BULLET #{self.bullet_count}] Pulled DOWN: ({move_x:.1f}, {move_y:.1f})")
                
                self.mouse_was_down = True
                return True
            else:
                # Mouse was already down - this is sustained fire (auto/burst)
                # The game fires bullets continuously, so we need to keep pulling
                
                # If enough time has passed since last "shot", apply more comp
                # Auto fire rate ~10-15 shots/sec, so ~66-100ms between shots
                time_since_last = now - self.last_shot_time
                
                if time_since_last >= BURST_RESET_TIME:
                    self.bullet_count += 1
                    self.last_shot_time = now
                    
                    # Progressive compensation (more bullets = harder recoil)
                    progression = min(self.bullet_count, 8)  # Cap at 8 bullets
                    extra = progression * 1.5  # Extra pull per additional bullet
                    
                    move_y = RECOIL_Y_PER_SHOT + extra
                    move_x = random.uniform(-RECOIL_X_PER_SHOT * progression * 0.3, 
                                            RECOIL_X_PER_SHOT * progression * 0.3)
                    
                    move_mouse(move_x, move_y)
                    print(f"  [BURST #{self.bullet_count}] Pulled DOWN: ({move_x:.1f}, {move_y:.1f})")
                    return True
        else:
            # Mouse released - reset
            if self.mouse_was_down:
                print(f"  [RESET] Fired {self.bullet_count} bullets total")
                self.bullet_count = 0
            self.mouse_was_down = False
        
        return False


# ============================================================
# MAIN
# ============================================================

def find_game_window():
    def enum_callback(hwnd, results):
        title = win32gui.GetWindowText(hwnd)
        patterns = ["knives out", "荒野行动", "knivesout", "荒野"]
        if any(p in title.lower() for p in patterns):
            results.append((hwnd, title))
        return True
    
    windows = []
    win32gui.EnumWindows(enum_callback, windows)
    if not windows:
        return None
    hwnd, title = windows[0]
    print(f"[+] Found: \"{title}\"")
    return hwnd


def main():
    print("=" * 60)
    print("  Knives Out - Pure Recoil Compensation")
    print(f"  RECOIL_Y_PER_SHOT = {RECOIL_Y_PER_SHOT}")
    print("=" * 60)
    
    hwnd = find_game_window()
    if not hwnd:
        input("Press Enter...")
        return
    
    win32gui.SetForegroundWindow(hwnd)
    print("\n[!] Switch to game window")
    print("[!] Hold left click to test recoil control")
    print("[!] Adjust RECOIL_Y_PER_SHOT in the script if needed")
    print("[!] Press Ctrl+C to stop\n")
    
    time.sleep(2)
    
    recoil = RecoilControl()
    
    try:
        while True:
            recoil.update()
            time.sleep(0.002)  # ~500 Hz polling rate
            
    except KeyboardInterrupt:
        print("\n[+] Stopped.")


if __name__ == "__main__":
    main()