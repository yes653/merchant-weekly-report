@echo off
setlocal
cd /d "%~dp0"
title 商户准入周报 - 数据备份
echo ==========================================
echo    商户准入周报 - 一键备份数据
echo ==========================================
echo.
echo 导出目录：%~dp0_backup
echo.
python scripts\export_supabase.py "%~dp0_backup"
if errorlevel 1 goto fail
echo.
echo 备份完成，本次生成的文件：
dir /b /o-d "%~dp0_backup"
echo.
echo 把 _backup 目录整个拷到移动硬盘或网盘，就多一份异地副本。
pause
exit /b 0

:fail
echo.
echo [失败] 导出出错，先确认能上网、Supabase 项目没有被暂停。
pause
exit /b 1
