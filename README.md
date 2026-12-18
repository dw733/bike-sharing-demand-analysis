# Bike-sharing demand analysis

**Sunday had the lowest average daily rentals (4,229).** Across 731 days, Monday through Friday averaged 4,551 rentals compared with 4,390 on weekends. Sunday at 5 a.m. averaged 8.69 rentals across 98 observed Sundays. That makes it a candidate for a local capacity check.

[**Compare hourly rentals**](https://dw733.github.io/applied-data-science-portfolio/bikes.html) · [Download HTML](https://github.com/dw733/bike-sharing-demand-analysis/raw/refs/heads/main/explore.html)

![Bike-sharing demand analysis interactive preview](preview.png)

Run `python hourly.py` to download and verify the UCI archive and rebuild the [hourly table](hourly.json). SQLite reconciles all 17,379 observations against daily totals and ranks the hours within each weekday. Missing hours are excluded. The data describes Capital Bikeshare in 2011–12.

[![Project checks](https://github.com/dw733/bike-sharing-demand-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/dw733/bike-sharing-demand-analysis/actions/workflows/tests.yml)

## The question, the finding, and what I would recommend

The analysis explores a maintenance-planning question: which days are quiet enough to schedule lower-demand work without taking capacity away from riders? The revised analysis presents the answer, its size, and its limits together.

The calendar view answers it at the day level. A rolling previous-week baseline tracks demand better than any frozen calendar average, so a planner should re-check the week before a planned outage rather than trusting a figure fixed at the start of the year.

**The recommendation that follows is deliberately narrow.** The threshold flags observed candidate days; confirming one needs site capacity data this dataset does not contain. Every average on the screen carries its observation count, and sparse subsets are labelled, so a reader can see when a percentage is resting on too few days to act on.

**Caveat:** the data is Capital Bikeshare in the United States, 2011–2012, not Durham Region. It demonstrates the method; a local version needs a local dataset.

The reproducible report uses 731 daily records, bundled with provenance and CC BY 4.0 attribution.

**Power BI status:** editable source definitions have passed schema and field-binding checks. Power BI Desktop rendering, refresh and DAX execution remain unverified. The HTML report and Python analysis have been run.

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

The original PBIX was not available. The repository contains a reconstructed editable project with explicit Power Query, DAX and report definitions:

[Open BikeMaintenance.pbip](powerbi/BikeMaintenance.pbip) · [Power Query](powerbi/RentalDays.m) · [DAX measures](powerbi/Measures.dax) · [Setup and validation](powerbi/README.md)

The PBIR JSON and field bindings pass Microsoft-schema validation, and the visual fields are checked against the model. The source definitions have been built and validated; Power BI Desktop has not yet been used to open the project on Windows, so native rendering, refresh and DAX execution are unverified. The HTML report and Python analysis have been run. This is a reconstruction, not a recovered original PBIX.

## What a maintenance view can conclude

The lower-demand threshold is fixed from the 2011 training-year 25th percentile. It highlights observed candidate days; it does not identify an intra-day maintenance window, prove a weather effect or guarantee future demand. A local version would require an actual local dataset.

The original [dashboard SVG](dashboard.svg) is retained as a historical coursework visual. New claims come from the reproducible pipeline.

[Verification record](docs/VERIFICATION.md) · [Code walkthrough](docs/INTERVIEW_GUIDE.md)

Coursework with a personal extension. AI assistance used for development and documentation.
