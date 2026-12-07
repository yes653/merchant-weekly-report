@echo off
setlocal
cd /d "%~dp0"
title 商户准入周报 - 数据备份
set DEST=D:/商户周报备份
echo ==========================================
echo    商户准入周报 - 一键备份数据
echo ==========================================
echo.
if not exist "%DEST%" mkdir "%DEST%"
if not exist "%DEST%" goto nodir
echo 导出目录：%DEST%
echo.
python scripts\export_supabase.py "%DEST%" --subdir
if errorlevel 1 goto fail
echo.
echo 备份完成，现有备份（最新的在最上面）：
echo.
dir /b /ad /o-d "%DEST%"
echo.
echo 建议每月把该目录整个拷到移动硬盘或网盘，多一份异地副本。
pause
exit /b 0

:nodir
echo [失败] 建不了 %DEST%，先确认 D 盘在不在。
pause
exit /b 1

:fail
echo.
echo [失败] 导出出错，先确认能上网、Supabase 项目没有被暂停。
pause
exit /b 1
