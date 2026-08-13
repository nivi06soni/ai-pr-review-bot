@echo off
setlocal

REM Create a local Python virtual environment if it does not already exist.
if not exist venv (
    python -m venv venv
)

REM Install the project's Python dependencies into the virtual environment.
call venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt

REM Create a local .env file from the template without overwriting existing secrets.
if not exist .env (
    copy .env.example .env
    echo Created .env from .env.example. Fill in your real API keys and webhook secret.
) else (
    echo .env already exists. Leaving it unchanged.
)

echo Setup complete.
