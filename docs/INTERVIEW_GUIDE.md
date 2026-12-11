# Explain the demand analysis

Start with the question: which observed lower-demand days might be worth reviewing for maintenance? The data contains 731 daily records from a historical US bike-sharing system. It cannot identify an hourly maintenance window or describe a current Ontario service.

Read `analysis.py` in this order:

1. `read_data` checks unique dates, required observations and whether casual plus registered rentals reconcile with the total.
2. `calendar_predict` learns weekday or month-and-weekday means from the permitted training period.
3. `run` uses late 2011 for calendar-model selection, then compares predictions against all of 2012. The previous-week benchmark reads earlier observations; it never reads the target day's rentals.
4. `render` creates a self-contained report. Every filtered average retains its observation count. Actual weather is a descriptive filter rather than a known-ahead prediction input.

Be ready to explain why a simple previous-week baseline beats the frozen calendar means, why an average needs a denominator, and why a sparse filtered subset deserves less confidence.

For Power BI, trace the same measures through `powerbi/RentalDays.m` and `powerbi/Measures.dax`. Schema and field-binding checks have run. Native Power BI Desktop rendering, refresh and DAX execution still need a Windows check.
