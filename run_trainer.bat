@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"
title Grail - HoMM3 Trainer

:: Step 1: Detect working Python
set "PY_CMD="

:: Check 'python' in PATH
python -c "import sys; sys.exit(0)" >nul 2>&1
if not errorlevel 1 (
    set "PY_CMD=python"
    goto check_libs
)

:: Check Python Launcher 'py -3'
py -3 -c "import sys; sys.exit(0)" >nul 2>&1
if not errorlevel 1 (
    set "PY_CMD=py -3"
    goto check_libs
)

:: Check standard user installation folders
for /d %%D in ("%LocalAppData%\Programs\Python\Python3*") do (
    if exist "%%D\python.exe" (
        "%%D\python.exe" -c "import sys; sys.exit(0)" >nul 2>&1
        if not errorlevel 1 (
            set "PY_CMD=%%D\python.exe"
            goto check_libs
        )
    )
)

:: Check standard system-wide installation folders
for /d %%D in ("%ProgramFiles%\Python3*") do (
    if exist "%%D\python.exe" (
        "%%D\python.exe" -c "import sys; sys.exit(0)" >nul 2>&1
        if not errorlevel 1 (
            set "PY_CMD=%%D\python.exe"
            goto check_libs
        )
    )
)

:: If Python was not found at all, go to setup menu
goto missing_python

:check_libs
:: Step 2: Verify tkinter and ctypes
!PY_CMD! -c "import tkinter, ctypes" >nul 2>&1
if errorlevel 1 (
    cls
    echo ==============================================================================
    echo                   Grail - HoMM3 Trainer - Missing Libraries
    echo ==============================================================================
    echo Python was found, but the required standard UI library 'tkinter' is missing.
    echo.
    echo This usually occurs when using a minimal or custom Python installation.
    echo.
    echo To fix this:
    echo   1. Run your Python installer again.
    echo   2. Choose "Modify".
    echo   3. Ensure "tcl/tk and IDLE" is checked, then finish installation.
    echo ==============================================================================
    echo.
    pause
    exit /b 1
)

:: Step 3: Launch the Trainer
echo Starting Grail - HoMM3 Trainer...
!PY_CMD! homm3_gui.py
if errorlevel 1 (
    echo.
    echo Trainer closed or encountered an error.
    pause
)
exit /b 0

:missing_python
cls
echo ==============================================================================
echo             Grail - Heroes of Might and Magic III Trainer Setup
echo ==============================================================================
echo Python was not detected on this computer.
echo.
echo Grail runs natively using Python 3 and Tkinter.
echo It has zero external dependencies, but Python itself must be installed.
echo.
echo Please choose how you would like to proceed:
echo.
echo   [1] Automatically install Python via Windows Package Manager (winget)
echo   [2] Download and install official Python installer via PowerShell
echo   [3] Open Python.org download page in your browser (Manual Install)
echo   [4] Exit
echo.
echo ==============================================================================
set /p choice="Enter choice [1, 2, 3, or 4]: "

if "%choice%"=="1" goto install_winget
if "%choice%"=="2" goto install_powershell
if "%choice%"=="3" goto install_manual
if "%choice%"=="4" exit /b 0

echo Invalid selection.
timeout /t 2 >nul
goto missing_python

:install_winget
cls
echo ==============================================================================
echo Installing Python 3 via Windows Package Manager (winget)...
echo ==============================================================================
echo.
where winget >nul 2>&1
if errorlevel 1 (
    echo 'winget' is not available on this version of Windows.
    echo Falling back to PowerShell download...
    timeout /t 2 >nul
    goto install_powershell
)

echo Running winget install... Please approve the Windows UAC prompt if prompted.
echo.
winget install --id Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements
if errorlevel 1 (
    echo.
    echo winget install encountered an issue. Trying PowerShell installer instead...
    pause
    goto install_powershell
)

echo.
echo Python installation completed! Refreshing system PATH...
for /f "tokens=*" %%p in ('powershell -NoProfile -Command "[Environment]::GetEnvironmentVariable('Path', 'User') + ';' + [Environment]::GetEnvironmentVariable('Path', 'Machine')"') do set "PATH=%%p"

echo Verifying installation...
python -c "import tkinter, ctypes; print('Setup Success!')" >nul 2>&1
if not errorlevel 1 (
    echo Launching trainer...
    timeout /t 2 >nul
    python homm3_gui.py
    exit /b 0
)

echo Python installed, but PATH may require restarting this window.
echo Please close and double-click run_trainer.bat again!
pause
exit /b 0

:install_powershell
cls
echo ==============================================================================
echo Downloading and installing official Python installer via PowerShell...
echo ==============================================================================
echo.
echo Please wait while the official installer is downloaded...
echo.
powershell -NoProfile -Command ^
  "$installer = Join-Path $env:TEMP 'python-installer.exe';" ^
  "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12;" ^
  "Write-Host 'Downloading Python 3.12.6 from python.org...';" ^
  "(New-Object System.Net.WebClient).DownloadFile('https://www.python.org/ftp/python/3.12.6/python-3.12.6-amd64.exe', $installer);" ^
  "Write-Host 'Running installer... Please approve UAC if prompted.';" ^
  "Start-Process -FilePath $installer -ArgumentList '/passive', 'PrependPath=1', 'Include_pip=1', 'Include_tcltk=1' -Wait;" ^
  "Remove-Item -Force $installer -ErrorAction SilentlyContinue;" ^
  "Write-Host 'Python installer finished!';"

for /f "tokens=*" %%p in ('powershell -NoProfile -Command "[Environment]::GetEnvironmentVariable('Path', 'User') + ';' + [Environment]::GetEnvironmentVariable('Path', 'Machine')"') do set "PATH=%%p"

python -c "import tkinter, ctypes" >nul 2>&1
if not errorlevel 1 (
    echo Python installed successfully! Launching trainer...
    timeout /t 2 >nul
    python homm3_gui.py
    exit /b 0
)

echo.
echo Python was installed. If the trainer doesn't launch right away,
echo simply close this window and double-click run_trainer.bat!
pause
exit /b 0

:install_manual
cls
echo ==============================================================================
echo Manual Python Installation Guide
echo ==============================================================================
echo Opening https://www.python.org/downloads/ in your default browser...
start https://www.python.org/downloads/
echo.
echo *** CRITICAL STEP DURING MANUAL INSTALLATION: ***
echo --------------------------------------------------------------------------
echo On the very first screen of the Python installer, you MUST check the box:
echo.
echo     [X] Add python.exe to PATH
echo.
echo Then click "Install Now".
echo --------------------------------------------------------------------------
echo.
echo Once the installation completes:
echo Close this window and double-click run_trainer.bat again.
echo ==============================================================================
echo.
pause
exit /b 0

