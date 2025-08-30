@echo off
echo ========================================================
echo        TEST AI SUMMARY MENGGUNAKAN OLLAMA DIRECT
echo ========================================================
echo.
echo Testing 3 video extracted texts dengan Ollama model yang sama
echo Model: qwen2.5:14b (sama dengan config projek)
echo.

cd /d "D:\Projects\contentanalysis"

echo Menjalankan Python script untuk test Ollama API...
echo.

venv\Scripts\python.exe test_ollama_direct.py

echo.
echo Test selesai! Check output di atas untuk compare dengan projek anda.
pause