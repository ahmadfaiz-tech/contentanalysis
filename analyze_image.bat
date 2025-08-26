@echo off 
call venv\Scripts\activate.bat 
if "%1"=="" ( 
    echo Usage: analyze_image.bat <image_path> 
    pause 
    exit /b 1 
) 
python src/main.py analyze --path "%1" --type image 
pause 
