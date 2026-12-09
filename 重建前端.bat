@echo off
chcp 65001 >nul
echo 构建管理端...
cd /d "%~dp0admin"
if not exist node_modules npm install
call npm run build

echo 构建手机端...
cd /d "%~dp0mobile"
if not exist node_modules npm install
call npm run build

echo 完成，刷新浏览器即可看到最新界面。
pause
