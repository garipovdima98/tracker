@echo off
cd /d %~dp0

if not exist ".venv" (
    echo Создание виртуального окружения...
    python -m venv .venv
    call .venv\Scripts\activate
    pip install -r requirements.txt
) else (
    call .venv\Scripts\activate
)

echo.
echo   Локально:  http://127.0.0.1:8000
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4"') do (
    for /f "tokens=1" %%b in ("%%a") do echo   В сети:    http://%%b:8000
)
echo.

uvicorn backend.main:app --host 0.0.0.0 --port 8000
pause