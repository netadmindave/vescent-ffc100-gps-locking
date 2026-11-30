@echo off
rem Builds a portable "Vescent Comb-GPS Locking" for any Windows 10/11 (64-bit) PC - no Python needed there.
rem   build_exe.bat          -> dist\Vescent Comb-GPS Locking.exe   one file (unpacks itself at each start)
rem   build_exe.bat folder   -> dist\Vescent Comb-GPS Locking\      one folder (copy the whole folder; starts much faster)
rem
rem It builds in its own clean environment with numpy etc. from pip wheels - never Anaconda's numpy/scipy
rem (Intel MKL: a huge, slow-starting exe). Python comes from, in this order:
rem   1. a python.org Python 3.11-3.13 (the "py" launcher)  -> .build-venv
rem   2. otherwise Anaconda / Miniconda: a private environment in %LOCALAPPDATA%\vescentcomb-build\conda
rem      (your own environments are not touched)
setlocal EnableDelayedExpansion
cd /d "%~dp0"
set "HERE=%~dp0"
set "BP="

rem ---- 1. python.org Python ---------------------------------------------------------------------------
set "PYLAUNCH="
for %%V in (3.12 3.13 3.11) do (
    if not defined PYLAUNCH (
        py -%%V -c "import sys; sys.exit(0 if 'conda' not in sys.version.lower() else 1)" >nul 2>&1 && set "PYLAUNCH=py -%%V"
    )
)
if defined PYLAUNCH (
    echo Using python.org Python: !PYLAUNCH!
    if not exist ".build-venv\Scripts\python.exe" ( !PYLAUNCH! -m venv .build-venv || goto :fail )
    set "BP=%HERE%.build-venv\Scripts\python.exe"
    goto :build
)

rem ---- 2. Anaconda / Miniconda: a private, clean environment -------------------------------------------
set "CROOT="
if defined CONDA_EXE for %%I in ("%CONDA_EXE%\..\..") do set "CROOT=%%~fI"
if not defined CROOT for %%P in ("%USERPROFILE%\anaconda3" "%USERPROFILE%\miniconda3" "%LOCALAPPDATA%\anaconda3" "%LOCALAPPDATA%\miniconda3" "%ProgramData%\anaconda3" "%ProgramData%\miniconda3" "C:\anaconda3" "C:\miniconda3") do (
    if not defined CROOT if exist "%%~P\Scripts\conda.exe" set "CROOT=%%~P"
)
if not defined CROOT (
    echo Neither a python.org Python 3.11-3.13 nor Anaconda / Miniconda was found.
    echo Install Python 3.12 from https://www.python.org/downloads/windows/ ^("Install for me only" is fine^),
    echo or use the GitHub workflow "Build portable exe" ^(no install needed^).
    goto :fail
)
rem kept outside the project folder: Anaconda dislikes spaces in environment paths ("Vescent management")
set "ENV=%LOCALAPPDATA%\vescentcomb-build\conda"
if not exist "%ENV%\python.exe" (
    echo Creating a private build environment with Anaconda ^(first time only, a few minutes^)...
    "%CROOT%\Scripts\conda.exe" create -y -p "%ENV%" --override-channels -c conda-forge python=3.12 pip || goto :fail
)
rem what "conda activate" would do, so pip can use SSL; only numpy etc. from pip wheels go in (no MKL)
set "PATH=%ENV%;%ENV%\Library\mingw-w64\bin;%ENV%\Library\usr\bin;%ENV%\Library\bin;%ENV%\Scripts;%PATH%"
set "CONDA_PREFIX="
set "BP=%ENV%\python.exe"
echo Using Anaconda's Python in "%ENV%" with pip wheels

:build
"%BP%" -m pip install --upgrade pip pyinstaller || goto :fail
"%BP%" -m pip install --only-binary=:all: numpy PySide6 pyqtgraph pyserial packaging || goto :fail
"%BP%" -m pip install . || goto :fail
if /i "%~1"=="folder" (set "VC_ONEDIR=1") else (set "VC_ONEDIR=")
echo Building (a few minutes)...
"%BP%" -m PyInstaller --clean --noconfirm packaging\vescent_comb.spec || goto :fail
echo.
if defined VC_ONEDIR (
    echo Built: %HERE%dist\Vescent Comb-GPS Locking\   ^(copy the whole folder; run "Vescent Comb-GPS Locking.exe" inside^)
) else (
    echo Built: %HERE%dist\Vescent Comb-GPS Locking.exe
)
echo Test without hardware: add --sim
pause
exit /b 0

:fail
echo Build failed - see the messages above.
pause
exit /b 1
