[![Build Status](https://github.com/andgineer/hrcomparison/workflows/ci/badge.svg)](https://github.com/andgineer/hrcomparison/actions)
[![Coverage](https://raw.githubusercontent.com/andgineer/hrcomparison/python-coverage-comment-action-data/badge.svg)](https://htmlpreview.github.io/?https://github.com/andgineer/hrcomparison/blob/python-coverage-comment-action-data/htmlcov/index.html)
# Compare heart rate charts from different devices or different workouts

Plot heart rate from TCX, GPX, or FIT files on one chart to compare:

- **The same workout on several devices**: check how accurate a heart rate monitor is against
  another one worn at the same time. The chart shows clock time, so the recordings line up.
- **Different workouts**: see how your heart rate differed between workouts from different days.
  Add `-a` to start every chart at 00:00.

See example in the [Article comparing heart rate monitors (Garmin vs Coospo vs Scosche)](https://sorokin.engineer/posts/en/heart_rates_sensor_garmin_vs_coospo_vs_scosche)

## Supported Devices and Formats

### Heart Rate Recording Devices
- Chest Straps: Polar H9/H10, Garmin HRM-Pro/HRM-Dual, Wahoo TICKR
- Optical Sensors: Garmin/Polar/Suunto watches, Apple Watch

### File Formats
- TCX: Garmin, Polar, Suunto devices
- GPX: Strava, Komoot (with heart rate in extensions)
- FIT: Garmin, Wahoo, modern Polar and Suunto devices

### Compatible Apps
Export your data from:
- Garmin Connect
- Polar Flow
- Suunto app
- Strava
- Nike Run Club
- Training Peaks
- Zwift
- Endomondo (legacy)

With that tool was created [Article with heart rate monitor comparison](https://sorokin.engineer/posts/en/heart_rates_sensor_garmin_vs_coospo_vs_scosche)

## Installation

### From PyPI (recommended)
```bash
pip install hrcomparison
```

### From Source
```bash
git clone https://github.com/andgineer/hrcomparison.git
cd hrcomparison
source ./activate.sh  # Creates venv, installs dependencies and activates
```

## Usage

```bash
hrcomparison --help

Usage: hrcomparison [OPTIONS] [FOLDER]

  Compare heart rate charts from different devices or different workouts.

  FOLDER Folder with data files (.tcx, .gpx, or .fit). By default, current
  folder is used.

Options:
  -p, --prefix TEXT  Prefix to filter files in the FOLDER. If not specified,
                     all files will be used.
  -o, --output TEXT  Output file name without extension. If not specified,
                     chart will be shown.
  -a, --align-start  Start every chart at 00:00 to compare workouts from
                     different times.
  --help             Show this message and exit.
```

### Examples

Show chart on screen from files with names starting with `2018` in `tests/resources` folder:
```bash
hrcomparison tests/resources -p 2018
```

Save chart as `my_comparison.svg` in the current folder from all files in it:
```bash
hrcomparison -o my_comparison
```

Compare different workouts from `my_workouts` folder, each starting at 00:00:
```bash
hrcomparison my_workouts -a
```

## Coverage report
* [Codecov](https://app.codecov.io/gh/andgineer/hrcomparison/tree/master/src)
* [Coveralls](https://coveralls.io/github/andgineer/hrcomparison)
