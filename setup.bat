@echo off
chcp 65001 > nul
title FMYMPlayer セットアップ

echo ================================================
echo   FMYMPlayer セットアップ
echo ================================================
echo.

:: Python の確認
python --version > nul 2>&1
if errorlevel 1 (
    echo [エラー] Python が見つかりません。
    echo https://www.python.org/downloads/ からインストールしてください。
    echo PATH に python.exe を追加してください。
    pause
    exit /b 1
)

for /f "tokens=*" %%i in ('python --version') do set PYVER=%%i
echo [OK] %PYVER% を検出しました。
echo.

:: pip の確認
python -m pip --version > nul 2>&1
if errorlevel 1 (
    echo [エラー] pip が見つかりません。
    pause
    exit /b 1
)

:: パッケージのインストール
echo [1/4] pip を最新化中...
python -m pip install --upgrade pip --quiet

echo [2/4] 依存パッケージをインストール中...
python -m pip install -r fmymplayer\requirements.txt
if errorlevel 1 (
    echo [エラー] パッケージのインストールに失敗しました。
    pause
    exit /b 1
)
echo [OK] パッケージのインストール完了
echo.

:: FFmpeg の確認（MP3変換に必要）
echo [3/4] FFmpeg の確認...
ffmpeg -version > nul 2>&1
if errorlevel 1 (
    echo [警告] FFmpeg が見つかりません。
    echo         YouTube から MP3 変換を行うには FFmpeg が必要です。
    echo         https://ffmpeg.org/download.html からダウンロードし、
    echo         PATH に追加してください。
    echo.
) else (
    echo [OK] FFmpeg を検出しました。
    echo.
)

:: api_key.txt の確認・生成
echo [4/4] API キー設定の確認...
if not exist fmymplayer\api_key.txt (
    echo [情報] fmymplayer\api_key.txt が見つかりません。テンプレートを作成します。
    (
        echo # FMYMPlayer API Key Configuration
        echo # このファイルに各サービスの API キーを記入してください。
        echo # このファイルは Git にコミットしないでください。
        echo.
        echo # Flat.io API Key ^(https://flat.io/developers^)
        echo FLAT_API_KEY=your_flat_api_key_here
        echo.
        echo # Genius Lyrics API Key ^(https://genius.com/api-clients^)
        echo GENIUS_API_KEY=your_genius_api_key_here
    ) > fmymplayer\api_key.txt
    echo         必要に応じて fmymplayer\api_key.txt を編集してください。
) else (
    echo [OK] api_key.txt が存在します。
)
echo.

echo ================================================
echo   セットアップ完了！
echo.
echo   start.bat  — アプリを起動
echo   install.bat — デスクトップ/スタートメニューにショートカット作成
echo ================================================
echo.
pause
