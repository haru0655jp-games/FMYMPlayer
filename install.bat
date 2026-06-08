@echo off
chcp 65001 > nul
title FMYMPlayer インストーラー

echo ================================================
echo   FMYMPlayer インストーラー
echo ================================================
echo.

:: インストール先（このスクリプトのある場所）
set "APP_DIR=%~dp0"
set "START_BAT=%APP_DIR%start.bat"
set "ICON_PATH=%APP_DIR%fmymplayer\icon.png"

:: setup.bat が未実行の場合は先に実行
python -c "import PySide6" > nul 2>&1
if errorlevel 1 (
    echo [情報] 初回セットアップを実行します...
    call "%APP_DIR%setup.bat"
)

echo [1/3] デスクトップにショートカットを作成中...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ws = New-Object -ComObject WScript.Shell; ^
   $desktop = [System.Environment]::GetFolderPath('Desktop'); ^
   $s = $ws.CreateShortcut($desktop + '\FMYMPlayer.lnk'); ^
   $s.TargetPath = '%START_BAT%'; ^
   $s.WorkingDirectory = '%APP_DIR%'; ^
   $s.Description = 'FMYMPlayer - 音楽プレイヤー'; ^
   $s.Save()"
if errorlevel 1 (
    echo [警告] デスクトップショートカットの作成に失敗しました。
) else (
    echo [OK] デスクトップ: FMYMPlayer.lnk
)

echo [2/3] スタートメニューにショートカットを作成中...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ws = New-Object -ComObject WScript.Shell; ^
   $start = [System.Environment]::GetFolderPath('StartMenu') + '\Programs'; ^
   if (-not (Test-Path $start)) { New-Item -ItemType Directory -Path $start | Out-Null }; ^
   $s = $ws.CreateShortcut($start + '\FMYMPlayer.lnk'); ^
   $s.TargetPath = '%START_BAT%'; ^
   $s.WorkingDirectory = '%APP_DIR%'; ^
   $s.Description = 'FMYMPlayer - 音楽プレイヤー'; ^
   $s.Save()"
if errorlevel 1 (
    echo [警告] スタートメニューショートカットの作成に失敗しました。
) else (
    echo [OK] スタートメニュー: FMYMPlayer.lnk
)

echo [3/3] アンインストールスクリプトを作成中...
(
    echo @echo off
    echo chcp 65001 ^> nul
    echo echo FMYMPlayer のショートカットを削除しています...
    echo del /f /q "%%USERPROFILE%%\Desktop\FMYMPlayer.lnk" 2^>nul
    echo del /f /q "%%APPDATA%%\Microsoft\Windows\Start Menu\Programs\FMYMPlayer.lnk" 2^>nul
    echo echo 完了しました。
    echo pause
) > "%APP_DIR%uninstall.bat"
echo [OK] uninstall.bat を作成しました。
echo.

echo ================================================
echo   インストール完了！
echo.
echo   デスクトップの「FMYMPlayer」をダブルクリックして
echo   アプリを起動してください。
echo ================================================
echo.
pause
