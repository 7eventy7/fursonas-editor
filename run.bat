@echo off
rem Launch the editor against a site folder (Windows, no bash needed).
rem   run.bat ..\sonas
rem   set FURSONAS_SITE=..\sonas && run.bat
rem A relative path is resolved from the directory you run this in.
setlocal
set "EDITOR_DIR=%~dp0"

if not exist "%EDITOR_DIR%.venv\Scripts\python.exe" (
  echo This editor has no virtualenv yet. From the editor folder, run:
  echo   py -3 -m venv .venv
  echo   .venv\Scripts\pip install -r requirements.txt
  exit /b 1
)

if "%~1"=="" (
  "%EDITOR_DIR%.venv\Scripts\python.exe" "%EDITOR_DIR%app.py"
) else (
  "%EDITOR_DIR%.venv\Scripts\python.exe" "%EDITOR_DIR%app.py" --site "%~1"
)
