#!/bin/bash
cd "$(dirname "$0")/chatbot"
../venv/bin/python3 ingest.py "$@"
