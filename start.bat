@echo off
chcp 65001 >nul
echo ============================================================
echo    智能询价系统 - 启动脚本
echo ============================================================
echo.

cd /d "%~dp0"

echo [1/3] 检查端口 8081 是否被占用...
netstat -ano | findstr ":8081" | findstr "LISTENING" >nul
if %errorlevel%==0 (
    echo [WARN] 端口 8081 已被占用，正在释放...
    for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8081" ^| findstr "LISTENING"') do (
        taskkill /F /PID %%a >nul 2>&1
    )
    timeout /t 2 /nobreak >nul
    echo [OK] 端口已释放
) else (
    echo [OK] 端口 8081 空闲
)

echo.
echo [2/3] 检查 Python 环境...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] 未找到 python，请先激活虚拟环境或将 Python 加入 PATH
    pause
    exit /b 1
)
for /f "tokens=*" %%i in ('python --version') do echo [OK] %%i

echo.
echo [3/3] 启动智能询价系统...
echo 服务地址: http://localhost:8081
echo API文档: http://localhost:8081/docs
echo 按 Ctrl+C 停止服务
echo ============================================================
echo.

python main.py

pause
