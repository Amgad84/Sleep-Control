@echo off
setlocal
cd /d "%~dp0"
title Build Vice City Sleep Control

echo ==========================================
echo   VICE CITY - ONE FILE EXE BUILDER
echo ==========================================
echo.

if not exist "Vice_City_Sleep_Control.py" (
    echo ERROR: Vice_City_Sleep_Control.py was not found.
    echo Put this BAT file beside the Python file.
    echo.
    pause
    exit /b 1
)

set "PY_CMD=py -3.12"
%PY_CMD% --version >nul 2>nul
if errorlevel 1 (
    set "PY_CMD=py -3"
    %PY_CMD% --version >nul 2>nul
)
if errorlevel 1 (
    set "PY_CMD=python"
    %PY_CMD% --version >nul 2>nul
)
if errorlevel 1 (
    echo ERROR: Python was not found.
    echo Install Python 3.12 from https://www.python.org/downloads/windows/
    pause
    exit /b 1
)

echo [1/3] Checking Python:
%PY_CMD% --version
echo.

echo [2/3] Enabling pip with Python ensurepip...
%PY_CMD% -m ensurepip --upgrade
if errorlevel 1 goto pip_repair

%PY_CMD% -m pip --version >nul 2>nul
if errorlevel 1 goto pip_repair

echo.
echo Updating pip...
%PY_CMD% -m pip install --upgrade pip
if errorlevel 1 goto failed

echo.
echo Installing PyInstaller...
%PY_CMD% -m pip install --upgrade pyinstaller
if errorlevel 1 goto failed

echo.
echo [3/3] Building the single-file Windows application...
%PY_CMD% -m PyInstaller --noconfirm --clean --onefile --windowed --name "Vice City Sleep Control" "Vice_City_Sleep_Control.py"
if errorlevel 1 goto failed

echo.
echo ==========================================
echo BUILD SUCCESSFUL
echo Your EXE is here:
echo %~dp0dist\Vice City Sleep Control.exe
echo ==========================================
echo.
pause
exit /b 0

:pip_repair
echo.
echo ERROR: Python's ensurepip could not install pip.
echo.
echo Repair Python 3.12:
echo 1. Open Windows Settings - Apps - Installed apps.
echo 2. Find Python 3.12 and choose Modify.
echo 3. Choose Modify again, ensure "pip" is selected.
echo 4. Complete setup, then run this BAT again.
echo.
echo You can also reinstall Python from:
echo https://www.python.org/downloads/windows/
echo Keep "pip" and "Python Launcher" selected.
echo.
pause
exit /b 1

:failed
echo.
echo BUILD FAILED. Read the error message above.
echo.
pause
exit /b 1
