@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 goto :no_py

echo [1/1] 正在执行 AI 开发环境只读体检（0 系统改动）...
python "%~dp0scripts\setup_doctor.py" --mode probe --html-out "%~dp0开发环境体检报告.html"
if errorlevel 1 goto :run_err

echo.
echo 体检完成！已生成可视化报告：%~dp0开发环境体检报告.html
if exist "%~dp0开发环境体检报告.html" explorer.exe "%~dp0开发环境体检报告.html"
pause
exit /b 0

:no_py
echo [提示] 未在 PATH 中检测到 python（需 Python 3.10+）。
echo 请先安装 Python 3.10+（勾选 Add Python to PATH）后再双击运行。
pause
exit /b 1

:run_err
echo [异常] 体检脚本返回非零退出码，请检查上方输出信息。
pause
exit /b 1
