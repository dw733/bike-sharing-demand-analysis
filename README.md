# Bike-Sharing Demand Analysis

[![Project checks](https://github.com/dw733/bike-sharing-demand-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/dw733/bike-sharing-demand-analysis/actions/workflows/tests.yml)

I rebuilt the daily bike-demand analysis so someone can reproduce the metrics and inspect their denominators. The maintenance screen keeps filters, observation counts and simple forecast baselines visible.

The data is **Capital Bikeshare in the United States, 2011–2012**, not Durham Region. Its 731 daily records are bundled with provenance and CC BY 4.0 attribution.

## Explore the working report

Download or clone the repository and open [maintenance.html](maintenance.html). Filter year, month, weather and working-day status. Reset filters to restore all 731 days. Means are shown with their observation counts, and sparse subsets receive a warning.

```bash
# From the repository root:
python -m pip install -r requirements.txt
python analysis.py
python -m unittest -v
```

The first 305 days of 2011 fit the initial calendar baselines; the final 60 days select between them. Calendar means then refit on all 2011 data. All 366 days of 2012 form the final comparison. A rolling previous-week baseline performs substantially better than the frozen calendar means in this run.

The calendar alternatives tie on the late-2011 selection block: month cells unseen in training fall back to weekday means. The simpler weekday model remains the selected calendar reference.

Actual weather is used for descriptive filtering, not supplied as a known-ahead forecasting feature. Casual and registered rider counts sum to the target and are excluded from forecasting inputs.

[Complete evidence and test predictions](results/evidence.json) · [Dataset attribution](data/NOTICE.md)

## Power BI source project

The original PBIX was not available. I reconstructed an editable project with explicit Power Query, DAX and report definitions:

[Open BikeMaintenance.pbip](powerbi/BikeMaintenance.pbip) · [Power Query](powerbi/RentalDays.m) · [DAX measures](powerbi/Measures.dax) · [Setup and validation](powerbi/README.md)

The PBIR JSON and field bindings are schema-checked. Native Power BI Desktop rendering, refresh and DAX execution still need a Windows Desktop check; the HTML report and Python analysis have been run. This is a reconstruction, not a recovered original PBIX.

## What a maintenance view can conclude

The lower-demand threshold is fixed from the 2011 training-year 25th percentile. It highlights observed candidate days; it does not identify an intra-day maintenance window, prove a weather effect or guarantee future demand. A local version would require an actual local dataset.

The original [dashboard SVG](dashboard.svg) is retained as a historical coursework visual. New claims come from the reproducible pipeline.

Implementation and documentation used AI assistance.

[Verification record](docs/VERIFICATION.md) · [Code walkthrough](docs/INTERVIEW_GUIDE.md)
