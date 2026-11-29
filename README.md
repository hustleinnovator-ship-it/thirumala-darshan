# Tirumala darshan, day by day

An independent report of how many pilgrims have darshan at Tirumala each day, with
tonsures, hundi collection, laddus, Annaprasadam and queue figures. Every number comes
from TTD's daily posts on [news.tirumala.org](https://news.tirumala.org/category/darshan/).
This is not an official TTD site.

The report updates itself every morning at about 9:00 IST.

## Files

| File | What it does |
|---|---|
| `tirumala_darshan.py` | Reads TTD's daily posts and adds new days to `darshan.csv` |
| `make_report.py` | Builds the report from `darshan.csv` |
| `darshan.csv` | Every day since 7 July 2020 |
| `chart.umd.js`, `fonts/` | Chart library and fonts, embedded in the report so it works offline |
| `.github/workflows/update.yml` | The daily job that refreshes and publishes the report |
| `app.py`, `update_report.bat` | Run the report on your own Windows computer with a Refresh button |

## Run it yourself

```
pip install -r requirements.txt
python tirumala_darshan.py
python make_report.py darshan.csv darshan_report.html
```

Fonts: Tiro Telugu and Hind, both under the SIL Open Font License (see `fonts/`).
Charts: Chart.js, MIT License.
