@echo off
chcp 65001 >nul
cd /d "%~dp0backend"
if not exist ".venv\Scripts\python.exe" (
  echo [1/2] 创建虚拟环境并安装依赖...
  python -m venv .venv
  .venv\Scripts\python.exe -m pip install -r requirements.txt
)
echo [2/2] 启动服务：http://127.0.0.1:8000
start "" http://127.0.0.1:8000/reader/
.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
