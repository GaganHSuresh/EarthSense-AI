@echo off
echo ===================================================
echo Setting up and starting EarthSenseAI...
echo ===================================================

echo.
echo [1/4] Setting up Python Backend...
cd backend
if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)
call .venv\Scripts\activate.bat
echo Installing backend requirements (this may take a few minutes for ML libraries)...
pip install -r requirements.txt

echo.
echo [2/4] Starting Backend Server...
start cmd /k "title EarthSenseAI Backend && call .venv\Scripts\activate.bat && uvicorn main:app --reload"

cd ..

echo.
echo [3/4] Setting up React Frontend...
cd frontend
if not exist "node_modules" (
    echo Installing frontend dependencies...
    npm install
)

echo.
echo [4/4] Starting Frontend Server...
start cmd /k "title EarthSenseAI Frontend && npm start"

cd ..
echo ===================================================
echo Setup complete! Both servers are starting up in new windows.
echo ===================================================
pause
