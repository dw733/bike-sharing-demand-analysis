# Verification

Checked on December 11, 2026 with Python 3.12.

## Automated tests

`python -m unittest -v`: **4 tests passed**.

## Run and interaction checks

- python analysis.py: rebuilt metrics and the report from all 731 bundled daily observations.
- python powerbi/build_project.py --validate: 15 schema checks passed, with all visual fields bound to model fields.
- JavaScript DOM checks: the 2012 filter shows 366 observations and Reset restores 731.
- Native Power BI Desktop rendering, refresh and DAX evaluation were not performed. These checks require a Windows Desktop installation.

Interface interactions were checked with a JavaScript DOM runtime against the actual pages and running APIs. This checks controls and application logic; it does not establish native browser layout or rendering.

A dataset-byte check also verifies that the bundled CSV matches the recorded evidence hash. `.gitattributes` preserves the reference file without line-ending conversion.
