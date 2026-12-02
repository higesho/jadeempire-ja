@echo off
rem build dinput8.dll (run tools\make_data.py first to fill data\)
rem   build.bat       release -> dinput8.dll
rem   build.bat test  test build (cmd.txt input injection) -> test\dinput8.dll
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars32.bat" >nul
cd /d "%~dp0"
set O=obj
set OUT=dinput8.dll
set DEF=
if "%1"=="test" (
  set O=obj\test
  set OUT=test\dinput8.dll
  set DEF=/DJEJP_TEST
)
if not exist obj mkdir obj
if not exist %O% mkdir %O%
if not exist test mkdir test
rc /nologo /fo %O%\jejp.res jejp.rc || exit /b 1
cl /nologo /O2 /W3 /MT /LD /utf-8 /GS- %DEF% /Fo%O%\ jejp.c %O%\jejp.res /Fe:%OUT% /link /DEF:dinput8.def /IMPLIB:%O%\dinput8.lib kernel32.lib user32.lib dxguid.lib || exit /b 1
