# Austria Tourism Dashboard

This project is a one-page data dashboard for Austrian overnight-stay statistics. It combines accommodation statistics by country of origin and Austrian federal state, then turns the data into a clear seasonal tourism story with charts, metrics, and a short report.

The implementation is intentionally lightweight: Python prepares the data and generates static HTML / image artifacts without requiring a BI server.

## Highlights

- Combines semicolon-separated tourism CSV tables
- Computes seasonal overnight-stay metrics
- Highlights key countries of origin and Austrian regions
- Generates a static one-page dashboard
- Includes chart screenshots and SVG widgets
- Produces a short analysis report and summary metrics JSON

## Repository Structure

```text
build_tourism_dashboard.py   Main data preparation and dashboard generation script
run_dashboard.py             Small local server helper
dashboard.html               Generated dashboard
submission_report.html       Generated short report
analysis_report.md           Written analysis summary
summary_metrics.json         Exported dashboard metrics
screenshots/                 PNG chart exports
widgets/                     SVG chart widgets
```

The large raw combined CSV and submission ZIP are intentionally not included in this public repository.

## Run

If the source data is available locally, rebuild the dashboard with:

```bash
python build_tourism_dashboard.py
```

Place the original semicolon-separated CSV files under:

```text
data/source/
```

Serve the generated dashboard locally:

```bash
python run_dashboard.py
```

Or open `dashboard.html` directly in a browser.

## Outcome

The dashboard was submitted for a data analysis assignment and received positive feedback for the report quality, performance, and clear data storytelling.

## Notes

This repository contains the dashboard code and generated public-facing artifacts. Raw course submission archives and large intermediate data files are excluded.
