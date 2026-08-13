#!/usr/bin/env bash
set -euo pipefail

# Create a local Python virtual environment if it does not already exist.
if [ ! -d "venv" ]; then
  python3 -m venv venv
fi

# Install the project's Python dependencies into the virtual environment.
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt

# Create a local .env file from the template without overwriting existing secrets.
if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "Created .env from .env.example. Fill in your real API keys and webhook secret."
else
  echo ".env already exists. Leaving it unchanged."
fi

echo "Setup complete."
