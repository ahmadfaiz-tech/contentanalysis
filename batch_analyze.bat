@echo off 
call venv\Scripts\activate.bat 
if "%1"=="" ( 
    echo Usage: batch_analyze.bat <directory_path> 
    pause 
    exit /b 1 
) 
python src/main.py batch --path "%1" --output results.json 
pause 
