# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Compare heart rate charts from different devices or different workouts. This Python tool plots heart rate from TCX, GPX, or FIT files on one chart, either to check devices worn simultaneously against each other or to compare workouts from different times.

## Architecture

The codebase follows a parser pattern with:

- `base.py`: Abstract `ActivityParser` class defining the interface for parsing activity files
- `tcx.py`, `gpx.py`, `fit.py`: Concrete parser implementations for different file formats
- `activity_parser.py`: Factory function `get_parser()` that returns appropriate parser based on file extension
- `chart.py`: Main CLI application that creates comparison charts from parsed data

All parsers implement the same interface providing:
- Heart rate values and timestamps
- Statistics (min/max/average HR, distance, duration)
- Pace and location data where available

## Development Commands

**IMPORTANT**: Always activate the virtual environment by running `source ./activate.sh` - this will create venv, install dependencies and activate the venv.

### Dependencies
- Install development dependencies: `source ./activate.sh`
- Update requirements: `source ./activate.sh && make reqs` (upgrades pre-commit and recompiles requirements)

### Testing
- Run tests: `source ./activate.sh && pytest`
- Run tests with coverage: `source ./activate.sh && pytest --cov`
- Test files are in `tests/` directory using pytest framework

### Code Quality
- Run all checks (linting, type checking, formatting): `source ./activate.sh && pre-commit run --all-files`
- Pre-commit hooks are configured and should be updated with `make reqs`

### Version Management
- Release the current commit as a patch version (bug fixes): `source ./activate.sh && make ver-bug`
- Release the current commit as a minor version (new features): `source ./activate.sh && make ver-feature`
- Release the current commit as a major version (breaking changes): `source ./activate.sh && make ver-release`
- Preview the next version: `source ./activate.sh && make ver-bug DRY_RUN=1`
- Show the current version: `source ./activate.sh && make version`

**The Git tag `vX.Y.Z` is the version; no committed file holds it.** `make ver-*` tags the current
pushed commit and pushes only the tag, so a release has no commit or test run of its own. The publish
workflow looks up the CI run of that exact commit on the default branch, waits for it if needed, and
publishes only if it passed. After a failed or cancelled run, rerun CI, then the failed publish job.
Any other commit builds as `<last release>+g<hash>`, which PyPI refuses.

### Running the Tool
- Basic usage: `source ./activate.sh && hrcomparison [folder]`
- With file prefix filter: `source ./activate.sh && hrcomparison tests/resources -p 2018`
- Generate output file: `source ./activate.sh && hrcomparison -o output_name [folder]`
- Show help: `source ./activate.sh && hrcomparison --help`

## Key Dependencies
- `click`: CLI framework
- `matplotlib`: Chart generation
- `fitparse`, `gpxpy`, `lxml`: File format parsing
- `pytest`: Testing framework
- `mypy`, `pylint`: Code quality tools

## File Formats Supported
- TCX: Garmin, Polar, Suunto devices
- GPX: Strava, Komoot (with heart rate extensions)
- FIT: Garmin, Wahoo, modern Polar/Suunto devices

## Package Setup
- Modern Python packaging with `pyproject.toml`
- Installable via `pip install hrcomparison` (when published to PyPI)
- CLI command `hrcomparison` installed with package
- Uses absolute imports: `from hrcomparison.module import something`
- Package structure: `src/hrcomparison/` with proper `__init__.py`

## Important Notes
- Always activate venv with `source ./activate.sh` before running any commands
- Dependencies are synced from `requirements.txt` to `pyproject.toml` automatically via `make reqs`
- Tests require proper mocking of matplotlib components and legend handling
- Timezone-aware datetime handling to avoid deprecation warnings
