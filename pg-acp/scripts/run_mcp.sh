#!/bin/bash

echo "Starting PG-ACP..."

# Activate virtual environment
source ../venv/bin/activate

# Run FastAPI server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload