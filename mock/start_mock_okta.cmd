@echo off
setlocal
cd /d "%~dp0.."
uvicorn mock.mock_okta_server:app --host 127.0.0.1 --port 10000
