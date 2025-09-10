#!/usr/bin/env bash
echo "============================================"
echo "   Starting CSV-Clean-Merge (Streamlit GUI)"
echo "============================================"

# Create venv if it doesn’t exist
if [ ! -d "venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv venv
fi

# Activate venv
source venv/bin/activate

# Install requirements
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Run Streamlit app
echo "Launching app on http://localhost:8501 ..."
python3 -m streamlit run app.py
