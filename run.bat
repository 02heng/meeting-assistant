@echo off
cd /d "%~dp0"
set PYTHONPATH=%~dp0src
set HF_HOME=D:\meeting-assistant\hf
set HUGGINGFACE_HUB_CACHE=D:\meeting-assistant\hf\hub
set XDG_CACHE_HOME=D:\meeting-assistant\cache
set TORCH_HOME=D:\meeting-assistant\torch
".venv\Scripts\python.exe" -m meeting_assistant %*
