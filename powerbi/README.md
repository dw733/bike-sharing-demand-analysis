# Power BI reconstruction

This PBIP project uses PBIR report definitions and a TMSL semantic model. It is a source reconstruction; the original PBIX was unavailable.

## Open on Windows

1. Download or clone the entire repository.
2. Open BikeMaintenance.pbip in current Power BI Desktop. If your installation requires it, enable Power BI Project files and restart Desktop.
3. Refresh the model. The Power Query reads the bundled source snapshot through this repository's public raw GitHub URL. Use Anonymous web access if prompted.
4. Inspect the four KPI cards, year/month/weather/day-type slicers, weekday means and observation-count table.
5. Clear each slicer with its standard clear-selection control to restore the view.
6. Confirm all-source totals: 731 observed days and 3,292,679 rentals.
7. Compare filtered totals and averages with maintenance.html.
8. Save as PBIP to retain editable definitions. An optional local PBIX export is excluded from Git.

## Expected results after refresh

Start with all slicers cleared. Apply each filter in order, keeping the earlier selections. The low-demand cutoff stays at 2,132 rentals, the 25th percentile for 2011.

| Selection | Days | Total rentals | Daily average | Lower-demand days |
| --- | ---: | ---: | ---: | ---: |
| No filters | 731 | 3,292,679 | 4,504.3 | 108 |
| Year 2012 | 366 | 2,049,576 | 5,599.9 | 16 |
| Add Month 1 | 31 | 96,744 | 3,120.8 | 3 |
| Add WorkingDay 1 | 20 | 66,907 | 3,345.4 | 0 |
| Add Clear / partly cloudy | 11 | 39,828 | 3,620.7 | 0 |

Clear the four slicers again. Sunday should be the first weekday, with 105 observed days, a daily average of 4,228.8 rentals and 16 lower-demand days.

Run `python -m unittest test_powerbi -v` from the repository root to check these values against the CSV. The tests also compare the exported Power Query and DAX with the semantic model and check the weekday codes against the calendar. These numbers are calculated from the source data. Native Power BI results still need to be compared with them.

## What has been validated

[validation.json](validation.json) records Microsoft-schema validation of the report files and checks that visual fields exist in the model. Native rendering, refresh and DAX evaluation were not executed in this Linux workspace. Schema checks are not a substitute for opening Desktop.

Rebuild and validate from the powerbi folder:

```bash
python -m pip install jsonschema==4.26.0
python build_project.py --validate
```

The model uses the unmodified UCI daily snapshot committed under data/day.csv. Source hashes and attribution are in that folder. After any data update, rerun the Python analysis and rebuild the project so the recorded training threshold remains consistent.

Power Query is also exported as RentalDays.m. Measures.dax documents each measure. Total rentals sums filtered rental counts. Observed days counts the filtered daily rows. Average daily rentals divides those two values. Lower-demand days counts rows at or below the fixed 2011 training-year threshold.

[Microsoft PBIR documentation](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report) · [Microsoft semantic-model documentation](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-dataset)
