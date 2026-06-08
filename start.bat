@echo off
chcp 65001 > nul
title FMYMPlayer

:: Python の確認
python --version > nul 2>&1
if errorlevel 1 (
    echo [エラー] Python が見つかりません。
    echo setup.bat を先に実行してください。
    pause
    exit /b 1
)

:: 依存パッケージの簡易確認
python -c "import PySide6" > nul 2>&1
if errorlevel 1 (
    echo [エラー] PySide6 が見つかりません。
    echo setup.bat を実行してパッケージをインストールしてください。
    pause
    exit /b 1
)

:: アプリ起動
echo FMYMPlayer を起動しています...
python fmymplayer\main.py

if errorlevel 1 (
    echo.
    echo [エラー] アプリの起動に失敗しました。
    echo setup.bat を再実行してください。
    pause
)
