@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 goto :no_py

echo [1/2] 正在静默应用当前用户态开发调优并生成合并版管理员脚本...
python "%~dp0scripts\setup_doctor.py" --mode apply-user --admin-script-dir "%~dp0admin-tuning" --html-out "%~dp0优化后体检报告.html"

echo.
echo [2/2] 用户态配置已完成！
echo ----------------------------------------------------------------------
echo 下一步（仅需 1 次）：
echo 请打开当前文件夹下的 admin-tuning 目录，双击运行：
echo   Apply-DevAdminTuning.cmd
echo 在弹出的管理员确认框点一次“是”，即可开启 0.36ms localhost 快路与端口隔离！
echo （同目录已自动生成备份与一键还原脚本 Rollback-DevAdminTuning.cmd）
echo ----------------------------------------------------------------------
if exist "%~dp0优化后体检报告.html" explorer.exe "%~dp0优化后体检报告.html"
pause
exit /b 0

:no_py
echo [提示] 未在 PATH 中检测到 python（需 Python 3.10+）。
echo 请先安装 Python 3.10+（勾选 Add Python to PATH）后再双击运行。
pause
exit /b 1
