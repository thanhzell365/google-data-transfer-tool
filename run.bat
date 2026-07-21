@echo off
title Google Data Transfer Tool
echo Dang khoi chay ung dung chuyen doi du lieu Google...
python -m src.main
if %errorlevel% neq 0 (
    echo.
    echo [LOI] Co loi xay ra khi khoi chay ung dung!
    pause
)
