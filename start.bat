@echo off

cd /d "%~dp0"

set "PYTHONPATH=%CD%;%PYTHONPATH%"

if not exist ".venv" (
    python -m venv .venv
)

call .venv\Scripts\activate.bat

python -m pip install -r requirements.txt

python -m app.main %*
