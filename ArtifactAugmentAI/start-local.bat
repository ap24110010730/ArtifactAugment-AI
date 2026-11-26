@echo off
setlocal
cd /d "%~dp0"

set "PYTHON=%USERPROFILE%\Documents\Codex\venvs\artifactaugment\Scripts\python.exe"
if not exist "%PYTHON%" (
    echo Could not find the ArtifactAugment Python environment:
    echo %PYTHON%
    echo.
    pause
    exit /b 1
)

set "PORT=5001"
echo Starting ArtifactAugment AI at http://127.0.0.1:5001/
echo Keep this window open while using the app. Close it to stop the server.
echo.
"%PYTHON%" app.py
echo.
echo The app server stopped. Check any error shown above.
pause
