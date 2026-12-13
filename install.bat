@echo off
setlocal
cd /d "%~dp0"

if not exist "%~dp0requirements.txt" (
    echo ERROR: requirements.txt was not found.
    pause
    exit /b 1
)

where py >nul 2>&1
if not errorlevel 1 (
    py -3 --version >nul 2>&1
    if not errorlevel 1 (
        echo Creating a local Python environment...
        py -3 -m venv "%~dp0.venv"
        if errorlevel 1 goto environment_failed
        goto install_dependencies
    )
)

where python >nul 2>&1
if errorlevel 1 goto python_not_found

echo Creating a local Python environment...
python -m venv "%~dp0.venv"
if errorlevel 1 goto environment_failed

:install_dependencies
echo Installing dependencies into the local environment...
"%~dp0.venv\Scripts\python.exe" -m pip install -r "%~dp0requirements.txt"
if errorlevel 1 goto install_failed
goto install_complete

:python_not_found
echo ERROR: Python 3 was not found.
echo Install Python 3, then run this installer again.
pause
exit /b 1

:environment_failed
echo ERROR: Could not create the local Python environment.
echo Make sure Python 3 includes the venv module, then try again.
pause
exit /b 1

:install_failed
echo.
echo ERROR: Dependency installation failed.
echo Check your internet connection and Python/pip installation, then try again.
pause
exit /b 1

:install_complete
echo.
echo Dependencies installed successfully.
echo Start the game with .venv\Scripts\python.exe src\main.py
pause
exit /b 0
