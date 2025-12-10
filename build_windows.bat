@echo off
chcp 65001 >nul
echo.
echo ╔══════════════════════════════════════════════════════════════╗
echo ║         SD3 Converter - Windows Build Script                 ║
echo ║              שחייני הנגב - ממיר SD3                          ║
echo ╚══════════════════════════════════════════════════════════════╝
echo.

REM Check Python
python --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Python is not installed!
    echo Please install Python from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

echo [1/4] Installing dependencies...
pip install eel pyinstaller --quiet

echo [2/4] Cleaning previous builds...
if exist "dist" rmdir /s /q dist
if exist "build" rmdir /s /q build

echo [3/4] Building application...
pyinstaller ^
    --onedir ^
    --windowed ^
    --name "SD3-Converter" ^
    --icon "web\logo.ico" ^
    --add-data "web;web" ^
    --add-data "converter_core.py;." ^
    --hidden-import "bottle_websocket" ^
    --noconfirm ^
    --clean ^
    app.py

if not exist "dist\SD3-Converter\SD3-Converter.exe" (
    echo.
    echo [ERROR] Build failed! Check the errors above.
    pause
    exit /b 1
)

echo [4/4] Creating portable package...
cd dist
powershell -Command "Compress-Archive -Path 'SD3-Converter' -DestinationPath 'SD3-Converter-Portable.zip' -Force"
cd ..

echo.
echo ╔══════════════════════════════════════════════════════════════╗
echo ║                    BUILD SUCCESSFUL!                         ║
echo ╠══════════════════════════════════════════════════════════════╣
echo ║  Output folder: dist\SD3-Converter\                          ║
echo ║  Portable zip:  dist\SD3-Converter-Portable.zip              ║
echo ║                                                              ║
echo ║  To distribute: Share the zip file                          ║
echo ║  To run: Double-click SD3-Converter.exe                     ║
echo ╚══════════════════════════════════════════════════════════════╝
echo.
pause
