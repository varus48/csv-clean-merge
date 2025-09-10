@echo off
echo ============================================
echo   Starting CSV-Clean-Merge (Streamlit GUI)
echo ============================================

:: Create venv if it doesn’t exist
if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)

:: Activate venv
call venv\Scripts\activate

:: Install requirements
echo Installing dependencies...
pip install --upgrade pip
pip install -r requirements.txt

:: Run Streamlit app
echo Launching app on http://localhost:8501 ...
python -m streamlit run app.py

pause
