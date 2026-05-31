@echo off
echo Starting EcoVision...
cd /d d:\EcoVision
call venv\Scripts\deactivate.bat 2>nul
C:\Users\PC49\AppData\Local\Programs\Python\Python312\python.exe run.py
pause
