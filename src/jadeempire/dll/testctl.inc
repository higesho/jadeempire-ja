// 試験用（JEJP_TEST の時だけ）: JadeJP\cmd.txt の命令で DirectInput の入力を差し込む
//   key <DIK 16進> [押す ms]   例: key 1c 100（Enter）
//   mouse <x> <y>              カーソルの位置（窓の中の座標）
//   click [l|r]                ボタンを押して離す
//   shot <名前>                 （win.py が撮る。ここでは何もしない）
#include <dinput.h>

static volatile LONG g_keydown[256];   // 0 以外なら押している残り回数
static int g_mx = -1, g_my = -1, g_mbtn = 0, g_mbtn_n = 0;
static HWND g_hwnd;
static DWORD g_seq;

static void test_poll_cmd(void) {
  static DWORD last;
  DWORD now = GetTickCount();
  if (now - last < 50) return;
  last = now;
  char p[MAX_PATH]; snprintf(p, MAX_PATH, "%scmd.txt", g_jp);
  FILE *f = fopen(p, "r");
  if (!f) return;
  char line[256];
  while (fgets(line, sizeof line, f)) {
    unsigned k; int ms, x, y; char b[8];
    if (sscanf(line, "key %x %d", &k, &ms) >= 1) {
      if (sscanf(line, "key %x %d", &k, &ms) < 2) ms = 120;
      if (k < 256) g_keydown[k] = ms / 16 + 2;
      jlog("cmd key %02x %d", k, ms);
    } else if (sscanf(line, "mouse %d %d", &x, &y) == 2) {
      g_mx = x; g_my = y; jlog("cmd mouse %d %d", x, y);
    } else if (sscanf(line, "click %7s", b) >= 0 && strncmp(line, "click", 5) == 0) {
      g_mbtn = (b[0] == 'r') ? 1 : 0; g_mbtn_n = 6; jlog("cmd click");
    }
  }
  fclose(f);
  DeleteFileA(p);
}

typedef HRESULT (STDMETHODCALLTYPE *GetDeviceState_t)(IDirectInputDevice8A *, DWORD, LPVOID);
typedef HRESULT (STDMETHODCALLTYPE *GetDeviceData_t)(IDirectInputDevice8A *, DWORD, LPDIDEVICEOBJECTDATA, LPDWORD, DWORD);
typedef HRESULT (STDMETHODCALLTYPE *Acquire_t)(IDirectInputDevice8A *);
typedef HRESULT (STDMETHODCALLTYPE *CreateDevice_t)(IDirectInput8A *, REFGUID, LPDIRECTINPUTDEVICE8A *, LPUNKNOWN);
static GetDeviceState_t o_GetDeviceState;
static GetDeviceData_t o_GetDeviceData;
static Acquire_t o_Acquire;
static CreateDevice_t o_CreateDevice;
static void *g_kbd, *g_mouse;
static BYTE g_prevkey[256];

static HRESULT STDMETHODCALLTYPE my_Acquire(IDirectInputDevice8A *d) {
  HRESULT r = o_Acquire(d);
  return (d == g_kbd || d == g_mouse) ? DI_OK : r;
}

static HRESULT STDMETHODCALLTYPE my_GetDeviceState(IDirectInputDevice8A *d, DWORD cb, LPVOID data) {
  HRESULT r = o_GetDeviceState(d, cb, data);
  test_poll_cmd();
  if (d == g_kbd && cb >= 256) {
    if (FAILED(r)) { memset(data, 0, cb); r = DI_OK; }
    BYTE *k = (BYTE *)data;
    for (int i = 0; i < 256; i++)
      if (g_keydown[i] > 0) { k[i] = 0x80; InterlockedDecrement(&g_keydown[i]); }
  } else if (d == g_mouse && cb >= sizeof(DIMOUSESTATE)) {
    if (FAILED(r)) { memset(data, 0, cb); r = DI_OK; }
    DIMOUSESTATE *m = (DIMOUSESTATE *)data;
    if (g_mbtn_n > 0) {
      if (g_mbtn_n > 3) m->rgbButtons[g_mbtn] = 0x80;
      g_mbtn_n--;
    }
  }
  return r;
}

static HRESULT STDMETHODCALLTYPE my_GetDeviceData(IDirectInputDevice8A *d, DWORD cb, LPDIDEVICEOBJECTDATA od, LPDWORD n, DWORD fl) {
  DWORD cap = n ? *n : 0;
  HRESULT r = o_GetDeviceData(d, cb, od, n, fl);
  if (d != g_kbd || !n || !od || (fl & DIGDD_PEEK)) return r;
  if (FAILED(r)) { r = DI_OK; *n = 0; }
  test_poll_cmd();
  // 押した・離したの変化を足す
  DWORD cnt = *n;
  for (int i = 0; i < 256 && cnt < cap; i++) {
    BYTE now = g_keydown[i] > 0 ? 0x80 : 0;
    if (now != g_prevkey[i]) {
      LPDIDEVICEOBJECTDATA e = (LPDIDEVICEOBJECTDATA)((BYTE *)od + cnt * cb);
      memset(e, 0, cb);
      e->dwOfs = i; e->dwData = now; e->dwTimeStamp = GetTickCount(); e->dwSequence = ++g_seq;
      g_prevkey[i] = now; cnt++;
      if (now) InterlockedDecrement(&g_keydown[i]);
    } else if (now) InterlockedDecrement(&g_keydown[i]);
  }
  *n = cnt;
  return r;
}

static void hook_vt(void *obj, int idx, void *fn, void **old) {
  void **vt = *(void ***)obj;
  if (vt[idx] == fn) return;
  DWORD o; VirtualProtect(&vt[idx], 4, PAGE_READWRITE, &o);
  if (old && !*old) *old = vt[idx];
  vt[idx] = fn;
  VirtualProtect(&vt[idx], 4, o, &o);
}

static HRESULT STDMETHODCALLTYPE my_CreateDevice(IDirectInput8A *di, REFGUID g, LPDIRECTINPUTDEVICE8A *dev, LPUNKNOWN u) {
  HRESULT r = o_CreateDevice(di, g, dev, u);
  if (SUCCEEDED(r) && dev && *dev) {
    if (IsEqualGUID(g, &GUID_SysKeyboard)) g_kbd = *dev;
    else if (IsEqualGUID(g, &GUID_SysMouse)) g_mouse = *dev;
    else return r;
    hook_vt(*dev, 7, (void *)my_Acquire, (void **)&o_Acquire);
    hook_vt(*dev, 9, (void *)my_GetDeviceState, (void **)&o_GetDeviceState);
    hook_vt(*dev, 10, (void *)my_GetDeviceData, (void **)&o_GetDeviceData);
    jlog("hooked device %s", g_kbd == *dev ? "keyboard" : "mouse");
  }
  return r;
}

typedef BOOL (WINAPI *GetCursorPos_t)(LPPOINT);
static GetCursorPos_t o_GetCursorPos;
static BOOL WINAPI my_GetCursorPos(LPPOINT p) {
  BOOL r = o_GetCursorPos(p);
  if (g_mx >= 0) {
    if (!g_hwnd) g_hwnd = FindWindowA("JadeDirect3D", NULL);
    POINT q = {g_mx, g_my};
    if (g_hwnd) ClientToScreen(g_hwnd, &q);
    *p = q; r = TRUE;
  }
  return r;
}

static void test_after_create(void *di) {
  hook_vt(di, 3, (void *)my_CreateDevice, (void **)&o_CreateDevice);
}
