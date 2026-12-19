# Stock history in Tableau

Open [Book1.twb](Book1.twb) next to [MarksData.csv](MarksData.csv). The sample contains 5,954 NVDA records from 22 January 1999 to 16 September 2022. It is a historical snapshot. No Python installation is needed to view it.

Sheet 1 plots price measures with their open, high, low and close average. The saved year filter selects 2021 and 2022. Change the year filter to see other dates. If Tableau asks for a file, select **MarksData.csv** beside the workbook.

## Refresh the CSV

Use Python 3.12 in an isolated environment. From this directory run the following commands.

```sh
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS or Linux instead
# source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python Stock.py --symbol NVDA --output preview.csv
```

The tests use the bundled history and a simulated provider. The last command needs internet access and downloads adjusted daily prices with dividends and splits through yfinance. Dates use the exchange calendar. The importer keeps action-only dates with no price data, including the split on 12 September 2001.

Inspect **preview.csv** before replacing the sample. Run `python Stock.py` to fetch NVDA and replace the CSV beside the script, then refresh the Tableau data source. Use a separate output for another ticker. The CSV contains no ticker column, so keep one symbol per file.

An empty result, missing columns, duplicate dates, incomplete prices or a failed write leave the previous file in place. Back up any history you need to preserve before a successful refresh.
