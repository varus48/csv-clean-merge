# 🧹 CSV/Excel Clean & Merge (CLI + GUI)

A fast, local tool to **clean, standardize, de-duplicate and merge** spreadsheets (CSV/XLSX).  
Perfect for jobs like *“merge spreadsheets, remove duplicates, normalize emails/dates.”*

- **CLI script**: `cleanmerge.py` – automation & batch runs.  
- **GUI app**: `app.py` (Streamlit) – user-friendly interface.  
- **Fuzzy date parsing**: automatically handles messy date strings.  

---

## ✨ Features
- Merge multiple input files (CSV/XLSX)  
- Normalize headers (snake_case, ASCII, lowercase)  
- Trim whitespace in all cells  
- Force lowercase on selected columns (e.g., emails)  
- Robust **fuzzy date parsing** (English/US default)  
- Customizable date formats (`strftime`)  
- De-duplicate by key (keep first/last)  
- Drop unwanted columns  
- Export to CSV or XLSX  
- Auto-generated **report.txt** with stats  

---

## 🎥 Demo

### GUI in Action
Here’s the tool running in **Streamlit GUI**:  
uploading a messy file, applying cleaning options, and exporting the result.

![CSV Clean & Merge Demo](docs/demo.gif)

---

### Screenshot (App GUI)
Static view of the app after uploading a file and configuring cleaning options:

![CSV Clean & Merge Screenshot](docs/screenshot.png)

---

## 🚀 Quickstart for Developers

### CLI
```bash
python -m venv venv
source venv/bin/activate   # (Windows: venv\Scripts\activate)
pip install -r requirements.txt

python cleanmerge.py --in data1.csv data2.xlsx --out output.xlsx \
  --key email --keep first --strip --lower-cols email name \
  --date-cols created_at --date-format "%Y-%m-%d" --drop-cols notes
```

### GUI
```bash
pip install -r requirements.txt
streamlit run app.py
```
Open [http://localhost:8501](http://localhost:8501) in your browser.

---

## ⚡ CLI Arguments

- `--in` (one or more): input CSV/XLSX files  
- `--out`: output file (.csv or .xlsx)  
- `--key`: column used to de-duplicate (e.g., `email`)  
- `--keep`: which duplicate to keep (`first` | `last`)  
- `--strip`: trim whitespace in all cells  
- `--lower-cols`: columns to force lowercase (space-separated)  
- `--date-cols`: columns to normalize as dates (space-separated)  
- `--date-format`: destination date format (default `%Y-%m-%d`)  
- `--drop-cols`: columns to remove (space-separated)  

---

## 🗓️ Fuzzy Date Parsing

Messy or inconsistent date values are automatically normalized.  
The parser tries **pandas** first, then falls back to **dateutil** with `fuzzy=True`.

Examples accepted:
- `07/05/2023` → `2023-07-05`  
- `July 5, 2023` → `2023-07-05`  
- `05 Oct 23` → `2023-10-05`  
- `10-5-23` → `2023-10-05`

Presets in GUI:
- ISO (YYYY-MM-DD)  
- US (MM/DD/YYYY)  
- EU (DD/MM/YYYY)  
- Custom (`strftime`)  

---

## 🧪 Example Datasets

Inside `data/examples/` you will find:

- `messy.csv` → the raw, inconsistent input  
- `expected_output.csv` → the cleaned, standardized result  

### Input (`messy.csv`)
```csv
name,email,created_at,notes
Diana,diana2@YAHOO.com,July 5 2023,note 0
Eve,eve2@hotmail.com,7/22/23,note 1
Charlie,CHARLIE2@gmail.com,2023-05-01,note 2
Grace,grace1@outlook.com,05 Oct 23,note 3
Bob,bob1@yahoo.com,Oct 5, 2023,note 4
Alice,alice1@gmail.com,2023/10/05,note 5
Frank,frank1@YAHOO.com,10-5-23,note 6
Eve,eve2@hotmail.com,October 5 2023,duplicate email test
```

### Output (`expected_output.csv`)
```csv
name,email,created_at,notes
diana,diana2@yahoo.com,2023-07-05,note 0
charlie,charlie2@gmail.com,2023-05-01,note 2
grace,grace1@outlook.com,2023-10-05,note 3
bob,bob1@yahoo.com,2023-10-05,note 4
alice,alice1@gmail.com,2023-10-05,note 5
frank,frank1@yahoo.com,2023-10-05,note 6
eve,eve2@hotmail.com,2023-10-05,duplicate email test
```

---

## 🖥️ Easy Run for Clients (No Coding Needed)

Two ready-made scripts are included:

### GUI Mode (web interface)
- **Windows**: double-click `run_app.bat`  
- **Mac/Linux**: run `./run_app.sh` (after `chmod +x run_app.sh`)  
- Opens automatically at [http://localhost:8501](http://localhost:8501)  

### CLI Mode (one-shot file clean)
1. Put your file as `data/input.csv`  
2. Run:
   - **Windows**: double-click `run_cli.bat`  
   - **Mac/Linux**: run `./run_cli.sh`  
3. The cleaned file appears as `data/output.xlsx` and a `data/output.report.txt` is generated.  

---

## 📦 Deploy with Docker 

**Dockerfile** and `docker-compose.yml` are included.  

### Build & run:
```bash
docker build -t csv-clean-merge:1.0 .
docker run --rm -p 8501:8501 -v "$(pwd)/data:/data" csv-clean-merge:1.0
```

### Or with Compose:
```bash
docker compose up --build
```

Then open [http://localhost:8501](http://localhost:8501).  
All inputs/outputs can be placed in the `data/` folder.

---

## 📂 Repository Structure
```
csv-clean-merge/
 ├─ app.py
 ├─ cleanmerge.py
 ├─ requirements.txt
 ├─ run_app.bat
 ├─ run_app.sh
 ├─ run_cli.bat
 ├─ run_cli.sh
 ├─ Dockerfile
 ├─ docker-compose.yml
 ├─ .gitignore
 ├─ .dockerignore
 └─ data/
     └─ examples/
         ├─ messy.csv
         └─ expected_output.csv
     └─ docs/
         ├─ demo.gif
         └─ screenshot.png
```

---

## ⚙️ Tech
- Python 3.9+  
- pandas  
- openpyxl (XLSX support)  
- streamlit (GUI)  
- python-dateutil (fuzzy date parsing)  

---

## 📜 License
MIT
