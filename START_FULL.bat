@echo off
cd /d "%~dp0backend"
if not exist .env (
  echo Missing backend\.env. Follow KURULUM_TR.md first.
  pause
  exit /b 1
)
if not exist .venv\Scripts\python.exe (
  echo Missing Python virtual environment. Follow KURULUM_TR.md first.
  pause
  exit /b 1
)
echo Public website: http://127.0.0.1:5000
echo Admin login:    http://127.0.0.1:5000/admin/login
.venv\Scripts\python.exe app.py
pause
