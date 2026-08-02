@echo off
start "SeismoHack-RESTAPI" cmd /c "cd /d d:\Projects\Hackathon\SeismoHack\restapi && python -m uvicorn main:app --host 0.0.0.0 --port 9001 --reload"
timeout /t 2 /nobreak >nul
start "SeismoHack-Scrapper" cmd /c "cd /d d:\Projects\Hackathon\SeismoHack\scrapper && python -m bot"
timeout /t 1 /nobreak >nul
start "SeismoHack-Frontend" cmd /c "cd /d d:\Projects\Hackathon\SeismoHack\frontend && npm run dev"