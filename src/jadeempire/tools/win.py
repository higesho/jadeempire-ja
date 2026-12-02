# Jade Empire の窓を「起動したプロセス番号」で特定して撮影・操作する（前面の窓は見ない）
import ctypes, ctypes.wintypes as W, json, os, subprocess, sys, time
from PIL import Image

GAME = r'L:\Games\GOG\TocaRaceDriver3\Jade Empire'
STATE = os.path.join(os.path.dirname(__file__), '..', 'test', 'win.json')
SHOTS = os.path.join(os.path.dirname(__file__), '..', 'shots')
u = ctypes.windll.user32
g = ctypes.windll.gdi32
u.SetProcessDPIAware()

def save_state(d):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(d, open(STATE, 'w'))
def load_state():
    return json.load(open(STATE))

def windows_of(pid):
    res = []
    @ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def cb(h, l):
        p = W.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and u.IsWindowVisible(h):
            t = ctypes.create_unicode_buffer(256); u.GetWindowTextW(h, t, 256)
            c = ctypes.create_unicode_buffer(256); u.GetClassNameW(h, c, 256)
            r = W.RECT(); u.GetClientRect(h, ctypes.byref(r))
            res.append((h, t.value, c.value, r.right, r.bottom))
        return True
    u.EnumWindows(cb, 0)
    return res

def hwnd():
    st = load_state()
    ws = windows_of(st['pid'])
    ws = [w for w in ws if w[3] > 200]
    if not ws:
        raise SystemExit('window not found for pid %d' % st['pid'])
    return ws[0][0]

def shot(name='shot', scale=1.0):
    h = hwnd()
    r = W.RECT(); u.GetClientRect(h, ctypes.byref(r))
    w, hh = r.right, r.bottom
    hdc = u.GetDC(h)
    mdc = g.CreateCompatibleDC(hdc)
    bmp = g.CreateCompatibleBitmap(hdc, w, hh)
    g.SelectObject(mdc, bmp)
    u.PrintWindow(h, mdc, 3)  # PW_CLIENTONLY | PW_RENDERFULLCONTENT
    class BMI(ctypes.Structure):
        _fields_ = [('biSize', W.DWORD), ('biWidth', W.LONG), ('biHeight', W.LONG), ('biPlanes', W.WORD),
                    ('biBitCount', W.WORD), ('biCompression', W.DWORD), ('biSizeImage', W.DWORD),
                    ('biXPelsPerMeter', W.LONG), ('biYPelsPerMeter', W.LONG), ('biClrUsed', W.DWORD),
                    ('biClrImportant', W.DWORD)]
    bmi = BMI(); bmi.biSize = ctypes.sizeof(BMI); bmi.biWidth = w; bmi.biHeight = -hh
    bmi.biPlanes = 1; bmi.biBitCount = 32
    buf = ctypes.create_string_buffer(w * hh * 4)
    g.GetDIBits(mdc, bmp, 0, hh, buf, ctypes.byref(bmi), 0)
    g.DeleteObject(bmp); g.DeleteDC(mdc); u.ReleaseDC(h, hdc)
    img = Image.frombuffer('RGB', (w, hh), buf, 'raw', 'BGRX', 0, 1)
    if scale != 1.0:
        img = img.resize((int(w * scale), int(hh * scale)))
    os.makedirs(SHOTS, exist_ok=True)
    p = os.path.join(SHOTS, name + '.png')
    img.save(p)
    print(p, w, hh)

VK = {'enter': 0x0D, 'esc': 0x1B, 'space': 0x20, 'up': 0x26, 'down': 0x28, 'left': 0x25, 'right': 0x27,
      'tab': 0x09, 'back': 0x08}
def key(k, hold=0.05):
    h = hwnd()
    vk = VK.get(k.lower()) or ord(k.upper())
    sc = u.MapVirtualKeyW(vk, 0)
    u.PostMessageW(h, 0x100, vk, 1 | (sc << 16))
    time.sleep(hold)
    u.PostMessageW(h, 0x101, vk, 1 | (sc << 16) | (3 << 30))

def click(x, y, right=False):
    h = hwnd()
    lp = (int(y) << 16) | (int(x) & 0xFFFF)
    u.PostMessageW(h, 0x200, 0, lp)
    time.sleep(0.05)
    d, up_, mk = (0x204, 0x205, 2) if right else (0x201, 0x202, 1)
    u.PostMessageW(h, d, mk, lp); time.sleep(0.08); u.PostMessageW(h, up_, 0, lp)

def move(x, y):
    u.PostMessageW(hwnd(), 0x200, 0, (int(y) << 16) | (int(x) & 0xFFFF))

def start():
    env = dict(os.environ, __COMPAT_LAYER='RunAsInvoker')
    p = subprocess.Popen([os.path.join(GAME, 'JadeEmpire.exe')], cwd=GAME, env=env)
    save_state({'pid': p.pid})
    print('pid', p.pid)

if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'start': start()
    elif c == 'list':
        print(windows_of(load_state()['pid']))
    elif c == 'shot': shot(sys.argv[2] if len(sys.argv) > 2 else 'shot', float(sys.argv[3]) if len(sys.argv) > 3 else 1.0)
    elif c == 'key':
        for k in sys.argv[2:]:
            key(k); time.sleep(0.3)
    elif c == 'click': click(int(sys.argv[2]), int(sys.argv[3]))
    elif c == 'rclick': click(int(sys.argv[2]), int(sys.argv[3]), True)
    elif c == 'move': move(int(sys.argv[2]), int(sys.argv[3]))
    elif c == 'di':
        # DirectInput に差し込む（試験版 DLL）: di enter / di down 3 / di mouse 100 200 / di click
        DIK = {'esc': 0x01, 'enter': 0x1C, 'space': 0x39, 'up': 0xC8, 'down': 0xD0, 'left': 0xCB, 'right': 0xCD,
               'tab': 0x0F, 'w': 0x11, 'a': 0x1E, 's': 0x1F, 'd': 0x20, 'e': 0x12, 'q': 0x10, 'f': 0x21,
               'i': 0x17, 'j': 0x24, 'm': 0x32, 'c': 0x2E, 'back': 0x0E, '1': 0x02, '2': 0x03, '3': 0x04, '4': 0x05}
        a = sys.argv[2:]
        cmd = os.path.join(GAME, 'JadeJP', 'cmd.txt')
        h = hwnd()  # 前面にはせず、有効になったと知らせるだけ（入力を受け付けさせる）
        for m, w in ((0x1C, 1), (0x06, 1), (0x07, 0), (0x86, 1)): u.PostMessageW(h, m, w, 0)
        time.sleep(0.2)
        if a[0] == 'mouse': lines = ['mouse %s %s' % (a[1], a[2])]
        elif a[0] == 'click': lines = ['click ' + (a[1] if len(a) > 1 else 'l')]
        else:
            k = DIK[a[0]] if a[0] in DIK else int(a[0], 16)
            n = int(a[1]) if len(a) > 1 else 1
            ms = int(a[2]) if len(a) > 2 else 120
            lines = []
            for i in range(n):
                while os.path.exists(cmd): time.sleep(0.05)
                open(cmd, 'w').write('key %x %d\n' % (k, ms)); time.sleep(ms / 1000 + 0.35)
        for l in lines:
            while os.path.exists(cmd): time.sleep(0.05)
            open(cmd, 'w').write(l + '\n')
        time.sleep(0.3)
    elif c == 'kill':
        os.system('taskkill /F /PID %d' % load_state()['pid'])
