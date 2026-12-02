// Jade Empire 日本語化 dinput8.dll（代理）
// 訳の dialog.tlk と日本語のフォントを DLL の資源に持ち、初回に
// %LOCALAPPDATA%\JadeEmpireJP\ へ書き出して、ゲームが開くファイルをそちらへ振り替える。
// 開発中はゲームのフォルダに JadeJP フォルダがあればそちらを優先する（debug.txt があればログ）。
#define _CRT_SECURE_NO_WARNINGS
#include <windows.h>
#include <stdio.h>
#include <string.h>
#include <stdarg.h>
#include "jejp_res.h"

static HMODULE g_self, g_real;
static FARPROC g_fn[6];
static const char *g_names[6] = {"DirectInput8Create","DllCanUnloadNow","DllGetClassObject",
  "DllRegisterServer","DllUnregisterServer","GetdfDIJoystick"};
static char g_game[MAX_PATH];   // ゲームのフォルダ（末尾 \ 付き、小文字）
static size_t g_gamelen;
static char g_jp[MAX_PATH];     // 振り替え先のフォルダ（末尾 \ 付き）
static int g_on, g_debug;
static FILE *g_log;

static void load_real(void) {
  char p[MAX_PATH];
  if (g_real) return;
  GetSystemDirectoryA(p, MAX_PATH);
  strcat(p, "\\dinput8.dll");
  g_real = LoadLibraryA(p);
  for (int i = 0; i < 6; i++) g_fn[i] = g_real ? GetProcAddress(g_real, g_names[i]) : NULL;
}
static void jlog(const char *fmt, ...);
#define FWD(n, i) __declspec(naked) void p_##n(void) { __asm { call load_real } __asm { jmp dword ptr [g_fn + i*4] } }
#ifdef JEJP_TEST
#include "testctl.inc"
typedef HRESULT (WINAPI *DI8C_t)(HINSTANCE, DWORD, REFIID, LPVOID *, LPUNKNOWN);
HRESULT WINAPI p_DirectInput8Create(HINSTANCE h, DWORD v, REFIID r, LPVOID *out, LPUNKNOWN u) {
  load_real();
  HRESULT hr = ((DI8C_t)g_fn[0])(h, v, r, out, u);
  if (SUCCEEDED(hr) && out && *out && g_on) test_after_create(*out);
  return hr;
}
#else
FWD(DirectInput8Create, 0)
#endif
FWD(DllCanUnloadNow, 1)
FWD(DllGetClassObject, 2)
FWD(DllRegisterServer, 3)
FWD(DllUnregisterServer, 4)
FWD(GetdfDIJoystick, 5)

static void jlog(const char *fmt, ...) {
  if (!g_log) return;
  va_list ap; va_start(ap, fmt); vfprintf(g_log, fmt, ap); va_end(ap);
  fputc('\n', g_log); fflush(g_log);
}

typedef HANDLE (WINAPI *CreateFileA_t)(LPCSTR, DWORD, DWORD, LPSECURITY_ATTRIBUTES, DWORD, DWORD, HANDLE);
static CreateFileA_t o_CreateFileA;

static int redirect(const char *path, char *out) {
  char full[MAX_PATH], low[MAX_PATH];
  DWORD n = GetFullPathNameA(path, MAX_PATH, full, NULL);
  if (!n || n >= MAX_PATH) return 0;
  strcpy(low, full); _strlwr(low);
  if (strncmp(low, g_game, g_gamelen) != 0) return 0;
  snprintf(out, MAX_PATH, "%s%s", g_jp, full + g_gamelen);
  DWORD a = GetFileAttributesA(out);
  return a != INVALID_FILE_ATTRIBUTES && !(a & FILE_ATTRIBUTE_DIRECTORY);
}

// 英数字以外を含み、UTF-8 として正しい文字列なら Unicode に直す
static int u8w(const char *s, WCHAR *w) {
  const unsigned char *q;
  if (!s) return 0;
  for (q = (const unsigned char *)s; *q; q++) if (*q >= 0x80) break;
  if (!*q) return 0;
  return MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, s, -1, w, MAX_PATH) > 0;
}

static HANDLE WINAPI my_CreateFileA(LPCSTR name, DWORD acc, DWORD share, LPSECURITY_ATTRIBUTES sa,
                                    DWORD disp, DWORD flags, HANDLE tmpl) {
  char alt[MAX_PATH];
  if (name && !(acc & GENERIC_WRITE) && redirect(name, alt)) {
    if (g_debug) jlog("redirect %s -> %s", name, alt);
    return o_CreateFileA(alt, acc, share, sa, disp, flags, tmpl);
  }
  if (g_debug && name) jlog("open %s", name);
  WCHAR w[MAX_PATH];
  if (u8w(name, w)) return CreateFileW(w, acc, share, sa, disp, flags, tmpl);
  return o_CreateFileA(name, acc, share, sa, disp, flags, tmpl);
}

// セーブのフォルダ名は訳した文字列（UTF-8）から作られる。
// ANSI のままだと化けるので、UTF-8 の名前は Unicode 版の関数で扱い、
// 見つけた名前も UTF-8 で返す（英語だけの名前は今までどおり）。
static BOOL WINAPI my_CreateDirectoryA(LPCSTR p, LPSECURITY_ATTRIBUTES sa) {
  WCHAR w[MAX_PATH];
  if (u8w(p, w)) return CreateDirectoryW(w, sa);
  return CreateDirectoryA(p, sa);
}
static BOOL WINAPI my_RemoveDirectoryA(LPCSTR p) {
  WCHAR w[MAX_PATH];
  if (u8w(p, w)) return RemoveDirectoryW(w);
  return RemoveDirectoryA(p);
}
static BOOL WINAPI my_DeleteFileA(LPCSTR p) {
  WCHAR w[MAX_PATH];
  if (u8w(p, w)) return DeleteFileW(w);
  return DeleteFileA(p);
}
static int w2a_name(const WCHAR *w, char *a, int n) {
  int ascii = 1;
  for (const WCHAR *q = w; *q; q++) if (*q >= 0x80) { ascii = 0; break; }
  // 英語だけの名前、または UTF-8 にすると収まらない名前は ANSI のまま
  if (!ascii && WideCharToMultiByte(CP_UTF8, 0, w, -1, a, n, NULL, NULL) > 0) return 1;
  return WideCharToMultiByte(CP_ACP, 0, w, -1, a, n, NULL, NULL) > 0;
}
static void fd_w2a(const WIN32_FIND_DATAW *w, WIN32_FIND_DATAA *a) {
  a->dwFileAttributes = w->dwFileAttributes;
  a->ftCreationTime = w->ftCreationTime; a->ftLastAccessTime = w->ftLastAccessTime;
  a->ftLastWriteTime = w->ftLastWriteTime;
  a->nFileSizeHigh = w->nFileSizeHigh; a->nFileSizeLow = w->nFileSizeLow;
  a->dwReserved0 = w->dwReserved0; a->dwReserved1 = w->dwReserved1;
  w2a_name(w->cFileName, a->cFileName, MAX_PATH);
  WideCharToMultiByte(CP_ACP, 0, w->cAlternateFileName, -1, a->cAlternateFileName, 14, NULL, NULL);
}
static HANDLE WINAPI my_FindFirstFileA(LPCSTR p, LPWIN32_FIND_DATAA fd) {
  WCHAR w[MAX_PATH]; WIN32_FIND_DATAW fw;
  if (!p || !fd) return FindFirstFileA(p, fd);
  if (!u8w(p, w) && !MultiByteToWideChar(CP_ACP, 0, p, -1, w, MAX_PATH)) return FindFirstFileA(p, fd);
  HANDLE h = FindFirstFileW(w, &fw);
  if (h != INVALID_HANDLE_VALUE) fd_w2a(&fw, fd);
  return h;
}
static BOOL WINAPI my_FindNextFileA(HANDLE h, LPWIN32_FIND_DATAA fd) {
  WIN32_FIND_DATAW fw;
  if (!fd) return FindNextFileA(h, fd);
  BOOL r = FindNextFileW(h, &fw);
  if (r) fd_w2a(&fw, fd);
  return r;
}

static void patch_iat(HMODULE mod, const char *dll, const char *fn, void *newf, void **oldf) {
  BYTE *base = (BYTE *)mod;
  IMAGE_NT_HEADERS *nt = (IMAGE_NT_HEADERS *)(base + ((IMAGE_DOS_HEADER *)base)->e_lfanew);
  IMAGE_IMPORT_DESCRIPTOR *imp = (IMAGE_IMPORT_DESCRIPTOR *)(base +
      nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT].VirtualAddress);
  for (; imp->Name; imp++) {
    if (_stricmp((char *)(base + imp->Name), dll)) continue;
    IMAGE_THUNK_DATA *ot = (IMAGE_THUNK_DATA *)(base + imp->OriginalFirstThunk);
    IMAGE_THUNK_DATA *ft = (IMAGE_THUNK_DATA *)(base + imp->FirstThunk);
    for (; ot->u1.AddressOfData; ot++, ft++) {
      if (ot->u1.Ordinal & IMAGE_ORDINAL_FLAG) continue;
      IMAGE_IMPORT_BY_NAME *ibn = (IMAGE_IMPORT_BY_NAME *)(base + ot->u1.AddressOfData);
      if (strcmp((char *)ibn->Name, fn)) continue;
      DWORD old;
      VirtualProtect(&ft->u1.Function, 4, PAGE_READWRITE, &old);
      if (oldf) *oldf = (void *)ft->u1.Function;
      ft->u1.Function = (DWORD)newf;
      VirtualProtect(&ft->u1.Function, 4, old, &old);
    }
  }
}

static int is_dir(const char *p) {
  DWORD a = GetFileAttributesA(p);
  return a != INVALID_FILE_ATTRIBUTES && (a & FILE_ATTRIBUTE_DIRECTORY);
}

// 資源を書き出す。同じ中身が既にあれば書かない。
static int extract_one(int id, const char *rel) {
  HRSRC r = FindResourceA(g_self, MAKEINTRESOURCEA(id), (LPCSTR)RT_RCDATA);
  if (!r) return 0;
  DWORD sz = SizeofResource(g_self, r);
  const BYTE *p = (const BYTE *)LockResource(LoadResource(g_self, r));
  if (!p) return 0;
  char dst[MAX_PATH], tmp[MAX_PATH + 8];
  snprintf(dst, MAX_PATH, "%s%s", g_jp, rel);
  char *s = strrchr(dst, '\\');
  if (s) { *s = 0; CreateDirectoryA(dst, NULL); *s = '\\'; }
  HANDLE h = CreateFileA(dst, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, 0, NULL);
  if (h != INVALID_HANDLE_VALUE) {
    int same = 0;
    if (GetFileSize(h, NULL) == sz) {
      BYTE *buf = (BYTE *)HeapAlloc(GetProcessHeap(), 0, sz ? sz : 1);
      DWORD rd = 0;
      if (buf && ReadFile(h, buf, sz, &rd, NULL) && rd == sz && memcmp(buf, p, sz) == 0) same = 1;
      if (buf) HeapFree(GetProcessHeap(), 0, buf);
    }
    CloseHandle(h);
    if (same) return 1;
  }
  snprintf(tmp, sizeof tmp, "%s.new", dst);
  h = CreateFileA(tmp, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, 0, NULL);
  if (h == INVALID_HANDLE_VALUE) return 0;
  DWORD wr = 0;
  BOOL ok = WriteFile(h, p, sz, &wr, NULL) && wr == sz;
  CloseHandle(h);
  if (!ok) { DeleteFileA(tmp); return 0; }
  return MoveFileExA(tmp, dst, MOVEFILE_REPLACE_EXISTING) ? 1 : 0;
}

static int extract_all(void) {
  char base[MAX_PATH];
  DWORD n = GetEnvironmentVariableA("LOCALAPPDATA", base, MAX_PATH);
  if (!n || n >= MAX_PATH) return 0;
  snprintf(g_jp, MAX_PATH, "%s\\JadeEmpireJP\\", base);
  CreateDirectoryA(g_jp, NULL);
  if (!is_dir(g_jp)) return 0;
  int ok = 1;
  for (int i = 0; i < JEJP_NFILES; i++) ok &= extract_one(JEJP_FILES[i].id, JEJP_FILES[i].rel);
  return ok;
}

// 本体の行頭・行末禁則（句読点や小さい仮名を行頭に置かない）は旗が立たないと働かない。
// 旗を読む命令（test byte ptr [0x7ee680],1）がその場所にあるときだけ旗を立てる。
static void enable_kinsoku(void) {
  static const unsigned char sig[] = {0xF6, 0x05, 0x80, 0xE6, 0x7E, 0x00, 0x01};
  const unsigned char *a = (const unsigned char *)0x647b50, *b = (const unsigned char *)0x647e40;
  MEMORY_BASIC_INFORMATION mi;
  if (!VirtualQuery(a, &mi, sizeof mi) || mi.State != MEM_COMMIT) return;
  if (memcmp(a, sig, sizeof sig) != 0 || memcmp(b, sig, sizeof sig) != 0) { jlog("kinsoku: signature mismatch"); return; }
  volatile unsigned char *flag = (volatile unsigned char *)0x7ee680;
  if (!VirtualQuery((void *)flag, &mi, sizeof mi) || mi.State != MEM_COMMIT) return;
  *flag |= 1;
  jlog("kinsoku on");
}

static void init(void) {
  char p[MAX_PATH];
  GetModuleFileNameA(NULL, p, MAX_PATH);
  char *s = strrchr(p, '\\'); if (s) s[1] = 0;
  strcpy(g_game, p); _strlwr(g_game); g_gamelen = strlen(g_game);
  // JadeEmpire.exe 以外（設定ツールなど）では何もしない
  char exe[MAX_PATH]; GetModuleFileNameA(NULL, exe, MAX_PATH);
  s = strrchr(exe, '\\');
  if (!s || _stricmp(s + 1, "JadeEmpire.exe") != 0) return;

  char dev[MAX_PATH]; snprintf(dev, MAX_PATH, "%sJadeJP\\", p);
  if (is_dir(dev)) {
    strcpy(g_jp, dev);
    char dbg[MAX_PATH]; snprintf(dbg, MAX_PATH, "%sdebug.txt", g_jp);
    if (GetFileAttributesA(dbg) != INVALID_FILE_ATTRIBUTES) {
      g_debug = 1;
      char lp[MAX_PATH]; snprintf(lp, MAX_PATH, "%sjejp.log", g_jp);
      g_log = fopen(lp, "w");
    }
  } else if (!extract_all()) {
    MessageBoxA(NULL, "Jade Empire Japanese patch: failed to write files to %LOCALAPPDATA%\\JadeEmpireJP.\n"
                      "The game will run in English.", "Jade Empire JP", MB_OK | MB_ICONWARNING);
    return;
  }
  g_on = 1;
  enable_kinsoku();
  patch_iat(GetModuleHandleA(NULL), "KERNEL32.dll", "CreateFileA", (void *)my_CreateFileA, (void **)&o_CreateFileA);
  patch_iat(GetModuleHandleA(NULL), "KERNEL32.dll", "CreateDirectoryA", (void *)my_CreateDirectoryA, NULL);
  patch_iat(GetModuleHandleA(NULL), "KERNEL32.dll", "RemoveDirectoryA", (void *)my_RemoveDirectoryA, NULL);
  patch_iat(GetModuleHandleA(NULL), "KERNEL32.dll", "DeleteFileA", (void *)my_DeleteFileA, NULL);
  patch_iat(GetModuleHandleA(NULL), "KERNEL32.dll", "FindFirstFileA", (void *)my_FindFirstFileA, NULL);
  patch_iat(GetModuleHandleA(NULL), "KERNEL32.dll", "FindNextFileA", (void *)my_FindNextFileA, NULL);
#ifdef JEJP_TEST
  patch_iat(GetModuleHandleA(NULL), "USER32.dll", "GetCursorPos", (void *)my_GetCursorPos, (void **)&o_GetCursorPos);
#endif
  jlog("init game=%s jp=%s", g_game, g_jp);
}

BOOL WINAPI DllMain(HINSTANCE h, DWORD r, LPVOID x) {
  if (r == DLL_PROCESS_ATTACH) { g_self = h; DisableThreadLibraryCalls(h); init(); }
  return TRUE;
}
