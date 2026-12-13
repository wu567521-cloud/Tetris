@echo off
setlocal
cd /d "%~dp0"

echo Building a standalone Tetris executable...
py -3 -m PyInstaller --clean --noconfirm Tetris.spec
if errorlevel 1 (
    echo.
    echo Build failed.
    pause
    exit /b 1
)

echo.
echo Build complete: dist\Tetris.exe
pause
