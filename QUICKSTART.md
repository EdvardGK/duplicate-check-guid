# Quick Start Guide

## 1. Install Dependencies

```bash
pip install -r requirements.txt
```

## 2. Run the App

### Option A: Use the batch file (Windows)
```bash
run.bat
```

### Option B: Run directly
```bash
streamlit run main.py
```

## 3. Use the App

1. **App opens in browser** (usually `http://localhost:8501`)
2. **Upload IFC files** - Click "Last opp IFC-filer" and select one or more .ifc files
3. **View results** - See summary and detailed tables
4. **Download reports** - Click "Last ned PDF-rapport" for each file with duplicates
5. **Export data** - Download CSV with all duplicates

## What You'll See

### Summary Metrics
- Filer analysert
- Filer med duplikater
- Totalt duplikater
- Totalt elementer

### Results Table
Color-coded by severity:
- 🔴 Red = 6+ duplicates (critical)
- 🟠 Orange = 4-5 duplicates (high)
- 🟡 Yellow = 2-3 duplicates (moderate)

### Individual Reports
- Per-file detailed analysis
- PDF download button
- CSV export option

## Test Files

Test IFC files available at:
```
C:\Users\edkjo\DC\ACCDocs\Skiplum AS\Skiplum Backup\Project Files\10010 - Slemmestad\1. IFC\
```

## Tips

- **Multiple files:** Upload several files at once for batch analysis
- **Large files:** Files up to 500MB supported (may be slow for very large files)
- **PDF reports:** Generate professional reports for documentation
- **CSV export:** Export all data for further analysis in Excel

## Troubleshooting

**App won't start?**
- Check Python is installed: `python --version`
- Install dependencies: `pip install -r requirements.txt`

**Can't upload files?**
- Check file is .ifc format
- Check file size < 500MB

**PDF generation fails?**
- Ensure reportlab is installed: `pip install reportlab`

## Need Help?

Check the full [README.md](README.md) for more details.
