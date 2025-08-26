@echo off 
call venv\Scripts\activate.bat 
python src/main.py server --port 8088 
pause 
