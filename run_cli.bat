@echo off
echo ============================================
echo   Running CSV-Clean-Merge (CLI version)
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

:: Run the CLI tool
echo Cleaning file: data\input.csv ...
python cleanmerge.py --in data\input.csv --out data\output.xlsx --key email --keep last --strip --lower-cols email name --date-cols created_at --date-format "%%Y-%%m-%%d"

echo Done! Check data\output.xlsx and data\output.report.txt
pause
