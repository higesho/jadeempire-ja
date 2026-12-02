// DLL に埋め込むファイル（資源番号とゲームのフォルダからの相対パス）
#pragma once
typedef struct { int id; const char *rel; } jejp_file;
static const jejp_file JEJP_FILES[] = {
  {101, "dialog.tlk"},
  {102, "fonts\\asian.abc"},
  {103, "fonts\\asian.sbm"},
  {104, "fonts\\eurogui.abc"},
  {105, "fonts\\eurogui.sbm"},
  {106, "fonts\\eurodialog.abc"},
  {107, "fonts\\eurodialog.sbm"},
};
#define JEJP_NFILES (sizeof(JEJP_FILES) / sizeof(JEJP_FILES[0]))
