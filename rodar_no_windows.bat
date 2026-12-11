@echo off
setlocal
pushd "%~dp0"
if not exist .venv python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
if exist "%~dp0ffmpeg\bin\ffmpeg.exe" set "PATH=%~dp0ffmpeg\bin;%PATH%"
where ffmpeg >nul 2>nul
if errorlevel 1 (
  echo FFmpeg nao encontrado. Coloque ffmpeg.exe e ffprobe.exe na pasta ffmpeg\bin deste projeto.
  pause
  exit /b 1
)
python gerar_m3u.py --saida data
pause
popd
endlocal
