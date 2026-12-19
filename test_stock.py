import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree

import pandas as pd

from Stock import COLUMNS, OUTPUT, export_history, main


class ExportTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.output = Path(folder.name) / "prices.csv"
        self.output.write_text("previous")
        self.prices = pd.DataFrame(
            [[2, 3, 1, 2, 20, 0, 1.5], [1, 2, 1, 1, 10, 0, 0]],
            index=pd.to_datetime(["2022-01-04", "2022-01-03"]).tz_localize("Asia/Kolkata"),
            columns=COLUMNS,
        )

    def test_sorted_local_dates_and_exact_workbook_columns(self):
        export_history(self.prices.assign(Extra=42), self.output)
        saved = pd.read_csv(self.output)
        self.assertEqual(list(saved), ["Date", *COLUMNS])
        self.assertEqual(list(saved.Date), ["2022-01-03", "2022-01-04"])
        self.assertEqual(saved["Stock Splits"].iloc[1], 1.5)

    @patch("yfinance.Ticker")
    def test_command_with_offline_provider(self, ticker):
        ticker.return_value.history.return_value = self.prices
        with patch("sys.argv", ["Stock.py", "--symbol", "nvda", "--output", str(self.output)]):
            main()
        ticker.assert_called_once_with("NVDA")
        ticker.return_value.history.assert_called_once_with(
            period="max", interval="1d", auto_adjust=True, actions=True
        )
        self.assertEqual(len(pd.read_csv(self.output)), 2)

    def test_bad_download_never_overwrites_the_last_file(self):
        for data in [
            self.prices.iloc[:0], self.prices.drop(columns="Low"),
            self.prices.assign(Close=None), pd.concat([self.prices, self.prices]),
            self.prices.assign(Open="invalid"), self.prices.assign(Close=float("inf")),
        ]:
            with self.assertRaises(ValueError):
                export_history(data, self.output)
            self.assertEqual(self.output.read_text(), "previous")

    def test_failed_write_does_not_leave_partial_output(self):
        with patch.object(pd.DataFrame, "to_csv", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                export_history(self.prices, self.output)
        self.assertEqual(self.output.read_text(), "previous")
        self.assertEqual(list(self.output.parent.iterdir()), [self.output])

    def test_bundled_history_and_tableau_schema(self):
        workbook = ElementTree.parse(OUTPUT.with_name("Book1.twb"))
        connection = workbook.find(".//connection[@class='textscan']")
        self.assertEqual(connection.get("directory"), ".")
        self.assertEqual(connection.get("filename"), OUTPUT.name)
        columns = workbook.findall(".//column[@name='Stock Splits']")
        self.assertTrue(columns)
        self.assertTrue(all(col.get("datatype") == "real" for col in columns))
        history = pd.read_csv(OUTPUT, index_col="Date", parse_dates=True)
        export_history(history, self.output)
        self.assertEqual(len(pd.read_csv(self.output)), len(history))


if __name__ == "__main__":
    unittest.main()
