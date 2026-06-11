# bugzilla_helper_scripts

This repository provides utilities for interacting with the SUSE Bugzilla instance. 

## bz_retriever.py

This script queries the Bugzilla REST API to retrieve and aggregate bug statistics. It allows filtering by creator email and date range, outputs aggregated counts based on priority, product, and severity, and can optionally generate a time-series graph of bug creation dates. It only returns aggregated results in case of multiple creators.

### Requirements

* Python 3
* `requests`
* `matplotlib`

You can install the required external libraries using pip:

```bash
pip install requests matplotlib
```

### Usage

```bash
python bz_retriever.py [OPTIONS]
```

### Options

* `-f`, `--file`: Path to a text file containing Bugzilla user emails (separated by commas, spaces, or newlines).
* `-u`, `--user-emails`: One or more Bugzilla user emails provided directly via the command line.
* `--from-date`: Start date for the query in `YYYY-MM-DD` format.
* `--to-date`: End date for the query in `YYYY-MM-DD` format.
* `-l`, `--list-bugs`: Print the Bugzilla URLs for all discovered bugs.
* `--api-key`: Bugzilla API key. If not provided, the script will only return public bugs.
* `-g`, `--date-granularity`: Granularity for the time-series graph. Choices are `daily`, `weekly`, or `monthly`. Defaults to `daily`.
* `--save-graph`: File path to save the generated graph (e.g., `output.png`).

### Examples

**Query aggregated stats for a specific user:**
```bash
python bz_retriever.py -u user@example.com --api-key YOUR_API_KEY
```

**Query stats for multiple users listed in a file and list the bug URLs:**
```bash
python bz_retriever.py -f team.txt --api-key YOUR_API_KEY -l
```
(The file can contain emails separated by newlines, commas, spaces, or any combination of the three.)

**Query bugs within a date range, list the bug URLs and generate a weekly graph:**
```bash
python bz_retriever.py -u user@example.com --from-date 2023-01-01 --to-date 2023-12-31 --api-key YOUR_API_KEY --list --save-graph bugs.png -g weekly
```

*Note*: You can use the script without an api key, but it will only retrieve public bugs, and may lead to drastically reduced output.