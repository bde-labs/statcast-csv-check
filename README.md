# statcast-csv-check

Offline checker for local pitch-level CSV files, keys, and strike-zone geometry.

[![Checks](https://github.com/bde-labs/statcast-csv-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/statcast-csv-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen) ![MIT License](https://img.shields.io/badge/license-MIT-green)

Check local pitch-level CSV files with Python 3.9 or newer:

```sh
python3 -B -m statcast_csv_check [--json] FILE.csv...
bash check
```

The checker validates headers, row widths, keys, field values, play fields and strike-zone geometry. It reports probable changes in strike-zone definitions. Exit status is 0 for no errors, 1 for findings with errors, and 2 for invalid input or command usage. A clean run means the file is well formed and internally consistent only; it does not establish that tracking data are accurate.

All bundled sample CSVs are synthetic and invented. This tool ships no downloader or scraper. MLB's [Terms of Use](https://www.mlb.com/official-information/terms-of-use) restrict automated collection; users are responsible for how they obtained their files.

References: [CSV columns](https://baseballsavant.mlb.com/csv-docs), [ABS challenge system](https://www.mlb.com/news/abs-challenge-system-mlb-2026), and [ABS announcement](https://www.mlb.com/press-release/press-release-mlb-announces-abs-challenge-system-coming-to-the-major-leagues-beginning-in-the-2026-season).

## Quickstart

Run directly with `uvx` or install with `pipx` (Python 3.9+, zero dependencies):

```sh
# Run without installing on your own pitch-level CSV
uvx --from git+https://github.com/bde-labs/statcast-csv-check statcast-csv-check path/to/pitches.csv

# Or install as a CLI command
pipx install git+https://github.com/bde-labs/statcast-csv-check
statcast-csv-check path/to/pitches.csv

# Or clone the repository and run on a bundled sample
git clone https://github.com/bde-labs/statcast-csv-check.git && cd statcast-csv-check
python3 -B -m statcast_csv_check samples/good-2025.csv
```

The bundled clean sample exits 0 and prints:

```
samples/good-2025.csv:0 columns info: UTF-8 BOM stripped from header
summary samples/good-2025.csv: rows=21 tracked=21 automatic_ball=0 layout=statcast-search-119 zone_plane=operator-pre-2026 seasons=2025 errors=0 warnings=0 infos=1
```

## Contributing

Bug reports, sanitized fixtures, and rule ideas are welcome. Open an [issue](https://github.com/bde-labs/statcast-csv-check/issues) or start a [discussion](https://github.com/bde-labs/statcast-csv-check/discussions). Run `bash check` from the repository root.
