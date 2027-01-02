import os.path
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import click
import matplotlib.pyplot as plt
from matplotlib.dates import DateFormatter, date2num
from matplotlib.pyplot import legend

from hrcomparison.activity_parser import get_parser
from hrcomparison.base import ActivityParser


def parse_activity_file(filepath: str) -> ActivityParser | None:
    """
    Parse an activity file and return the parser instance.
    Returns None if parsing fails.
    """
    try:
        return get_parser(filepath)
    except Exception as exc:  # noqa: BLE001
        print(f"Error parsing {filepath}: {exc}")
        return None


def get_activity_files(folder: str, prefix: str = "") -> list[str]:
    """Get all supported activity files from the folder matching the prefix."""
    supported_extensions = (".tcx", ".gpx", ".fit")
    return [
        os.path.join(folder, f)
        for f in os.listdir(folder)
        if f.startswith(prefix) and f.lower().endswith(supported_extensions)
    ]


def plot_times(times: list[datetime], utc_offset: timedelta, align_start: bool) -> list[float]:
    if align_start:
        return [date2num(datetime(1970, 1, 1) + (t - times[0])) for t in times]  # type: ignore
    return [date2num(t + utc_offset) for t in times]  # type: ignore


@click.command()
@click.argument(
    "folder",
    type=click.Path(exists=True),
    default=".",
)
@click.option(
    "--prefix",
    "-p",
    "prefix",
    default="",
    help="Prefix to filter files in the FOLDER. If not specified, all files will be used.",
)
@click.option(
    "--output",
    "-o",
    "output",
    type=str,
    default=None,
    help="Output file name without extension. If not specified, chart will be shown.",
)
@click.option(
    "--align-start",
    "-a",
    "align_start",
    is_flag=True,
    help="Start every chart at 00:00 to compare workouts from different times.",
)
def compare_chart(folder: Path, prefix: str, output: str | None, align_start: bool) -> None:
    """Compare heart rate charts from different devices or different workouts.

    FOLDER Folder with data files (.tcx, .gpx, or .fit). By default, current folder is used.
    """

    fig, ax = plt.subplots()
    now_timestamp = time.time()
    utc_offset = datetime.fromtimestamp(now_timestamp) - datetime.fromtimestamp(
        now_timestamp,
        UTC,
    ).replace(tzinfo=None)
    ax.xaxis_date()
    ax.xaxis.set_major_formatter(DateFormatter("%H:%M"))  # type: ignore

    # Get list of activity files
    activity_files = get_activity_files(str(folder), prefix)
    if not activity_files:
        print(
            f"No supported activity files found in {folder}"
            + (f" with prefix '{prefix}'" if prefix else ""),
        )
        return

    # Process each activity file
    for filepath in activity_files:
        data = parse_activity_file(filepath)
        if data is None:
            continue

        # GPX allows points without a timestamp; GPX and FIT parsers report a missing HR as 0
        points = [
            (t, hr)
            for t, hr in zip(data.time_values, data.hr_values, strict=True)
            if t is not None and hr > 0
        ]
        if not points:
            print(f"No heart rate data with timestamps in {filepath}")
            continue
        times = [t for t, _ in points]
        hr_values = [hr for _, hr in points]

        # Extract sensor name from filename
        filename = os.path.basename(filepath)
        sensor = filename[len(prefix) :].split(".")[0]

        # Plot the data
        ax.plot(plot_times(times, utc_offset, align_start), hr_values, label=sensor)

    # Configure plot
    ax.grid(True)
    fig.autofmt_xdate()

    # Only show legend if there are labeled artists
    handles, labels = ax.get_legend_handles_labels()
    if labels:
        legend()

    ax.set_ylabel("Heart Rate (bpm)")
    ax.set_xlabel("Time from start" if align_start else "Time")

    # Handle output
    if output:
        plt.savefig(os.path.join(folder, f"{output}.svg"))
    else:
        plt.show()


if __name__ == "__main__":
    compare_chart()  # pylint: disable=no-value-for-parameter
