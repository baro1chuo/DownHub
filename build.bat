@echo off
rem Dong goi thanh dist\DownHub\DownHub.exe va dist\DownHub.zip (kem FFmpeg, Node)
setlocal
cd /d "%~dp0"
set "OUT=dist\DownHub"

rem May dong goi phai co san cac cong cu nay
for %%T in (ffmpeg ffprobe node) do (
  where %%T.exe >nul 2>nul || (echo Thieu %%T.exe tren may nay. & exit /b 1)
)

if not exist .venv python -m venv .venv || exit /b 1
.venv\Scripts\python -m pip install -q -U -r requirements.txt || exit /b 1
.venv\Scripts\python -m PyInstaller main.py --name "DownHub" --windowed --icon assets\icon.ico --add-data "assets;assets" --noconfirm --clean --collect-data customtkinter --collect-all yt_dlp_ejs || exit /b 1

mkdir "%OUT%\bin" || exit /b 1
for %%T in (ffmpeg ffprobe node) do call :bundle %%T || exit /b 1

echo Dang nen file zip...
if exist "%OUT%.zip" del "%OUT%.zip"
"%SystemRoot%\System32\tar.exe" -a -c -f "%OUT%.zip" -C dist "DownHub" || exit /b 1
echo Xong: "%OUT%.zip"
exit /b 0

rem Chep cong cu dau tien tim thay trong PATH, kem giay phep neu co
:bundle
for /f "delims=" %%P in ('where %1.exe') do (
  copy /y "%%P" "%OUT%\bin\" >nul || exit /b 1
  if exist "%%~dpPLICENSE" copy /y "%%~dpPLICENSE" "%OUT%\bin\%1-LICENSE.txt" >nul
  if exist "%%~dpP..\LICENSE" copy /y "%%~dpP..\LICENSE" "%OUT%\bin\%1-LICENSE.txt" >nul
  exit /b 0
)
exit /b 1
