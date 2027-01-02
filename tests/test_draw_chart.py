import traceback
from datetime import UTC, datetime, timedelta
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # Must be before importing matplotlib.pyplot or pylab!
import os
from unittest.mock import Mock

import matplotlib.pyplot as plt
import pytest
from click.testing import CliRunner
from matplotlib.axes import Axes
from matplotlib.dates import date2num
from matplotlib.figure import Figure

from hrcomparison import chart
from tests.conftest import RESOURCES


@pytest.fixture
def real_figures():
    yield
    plt.close("all")


def test_compare_chart(mocker):
    # Mock matplotlib
    fig_mock = Mock(spec=Figure)
    ax_mock = Mock(spec=Axes)
    ax_mock.xaxis = Mock()
    ax_mock.get_legend_handles_labels.return_value = ([], [])
    mocker.patch("matplotlib.pyplot.subplots", return_value=(fig_mock, ax_mock))
    mocker.patch("hrcomparison.chart.plt.show")
    mocker.patch("matplotlib.pyplot.savefig")

    # Mock file listing
    mocker.patch("os.listdir", return_value=["file1.tcx", "file2.tcx"])

    # Create two different mock parsers with different data
    mock_parser1 = Mock()
    mock_parser1.hr_values = [1, 2, 3]
    mock_parser1.time_values = [
        datetime(2023, 1, 1),
        datetime(2023, 1, 2),
        datetime(2023, 1, 3),
    ]

    mock_parser2 = Mock()
    mock_parser2.hr_values = [4, 5, 6]
    mock_parser2.time_values = [
        datetime(2023, 2, 1),
        datetime(2023, 2, 2),
        datetime(2023, 2, 3),
    ]

    # Make get_parser return different mock parsers for different files
    get_parser_mock = mocker.patch(
        "hrcomparison.chart.get_parser", side_effect=[mock_parser1, mock_parser2]
    )

    # Run test
    runner = CliRunner()
    result = runner.invoke(chart.compare_chart, [".", "--prefix", "", "--output", None])

    # Verify results
    assert result.exit_code == 0, traceback.format_exception(*result.exc_info)

    os.listdir.assert_called_once_with(".")
    assert get_parser_mock.call_count == 2
    assert get_parser_mock.call_args_list[0] == mocker.call(os.path.join(".", "file1.tcx"))
    assert get_parser_mock.call_args_list[1] == mocker.call(os.path.join(".", "file2.tcx"))

    # Verify both datasets were plotted
    assert ax_mock.plot.call_count == 2
    # Verify first plot call args
    assert ax_mock.plot.call_args_list[0][0][1] == [1, 2, 3]  # first hr_values
    # Verify second plot call args
    assert ax_mock.plot.call_args_list[1][0][1] == [4, 5, 6]  # second hr_values

    chart.plt.show.assert_called_once()


def test_compare_chart_with_output(mocker):
    # Mock matplotlib
    fig_mock = Mock(spec=Figure)
    ax_mock = Mock(spec=Axes)
    ax_mock.xaxis = Mock()
    ax_mock.get_legend_handles_labels.return_value = ([], [])
    mocker.patch("matplotlib.pyplot.subplots", return_value=(fig_mock, ax_mock))
    mocker.patch("matplotlib.pyplot.show")
    savefig_mock = mocker.patch("matplotlib.pyplot.savefig")

    # Mock file listing
    mocker.patch("os.listdir", return_value=["file1.tcx"])

    # Mock parser factory and parser
    mock_parser = Mock()
    mock_parser.hr_values = [1, 2, 3]
    mock_parser.time_values = [
        datetime(2023, 1, 1),
        datetime(2023, 1, 2),
        datetime(2023, 1, 3),
    ]

    get_parser_mock = mocker.patch("hrcomparison.chart.get_parser", return_value=mock_parser)

    # Run test
    runner = CliRunner()
    result = runner.invoke(chart.compare_chart, [".", "--prefix", "", "--output", "output"])

    # Verify results
    assert result.exit_code == 0, traceback.format_exception(*result.exc_info)

    os.listdir.assert_called_once_with(".")
    get_parser_mock.assert_called_once_with(os.path.join(".", "file1.tcx"))

    savefig_mock.assert_called_once()
    matplotlib.pyplot.show.assert_not_called()


def test_get_activity_files(mocker):
    mock_listdir = mocker.patch(
        "os.listdir",
        return_value=[
            "file1.tcx",
            "file2.gpx",
            "file3.fit",
            "file4.txt",
            "test1.tcx",
            "test2.gpx",
        ],
    )

    # Test without prefix
    files = chart.get_activity_files("testdir")
    assert len(files) == 5  # Should get all .tcx, .gpx, and .fit files
    assert all(f.endswith((".tcx", ".gpx", ".fit")) for f in files)

    # Test with prefix
    files = chart.get_activity_files("testdir", "test")
    assert len(files) == 2  # Should only get test1.tcx and test2.gpx
    assert all(os.path.basename(f).startswith("test") for f in files)


def test_parse_activity_file(mocker):
    mock_parser = Mock()
    get_parser_mock = mocker.patch(
        "hrcomparison.chart.get_parser",
        side_effect=[
            mock_parser,  # Success case
            ValueError("Unsupported format"),  # Failed case
            Exception("Parse error"),  # Error case
        ],
    )

    # Test successful parse
    result = chart.parse_activity_file("test.tcx")
    assert result == mock_parser

    # Test unsupported format
    result = chart.parse_activity_file("test.txt")
    assert result is None

    # Test parse error
    result = chart.parse_activity_file("bad.tcx")
    assert result is None


def test_compare_chart_no_files(mocker):
    # Mock matplotlib
    fig_mock = Mock(spec=Figure)
    ax_mock = Mock(spec=Axes)
    ax_mock.xaxis = Mock()
    ax_mock.get_legend_handles_labels.return_value = ([], [])  # Add the xaxis attribute
    mocker.patch("matplotlib.pyplot.subplots", return_value=(fig_mock, ax_mock))
    mocker.patch("hrcomparison.chart.plt.show")

    # Mock empty directory
    mocker.patch("os.listdir", return_value=[])

    runner = CliRunner()
    result = runner.invoke(chart.compare_chart, ["."])

    assert result.exit_code == 0
    assert "No supported activity files found" in result.output


def test_compare_chart_mixed_formats(mocker):
    fig_mock = Mock(spec=Figure)
    ax_mock = Mock(spec=Axes)
    ax_mock.xaxis = Mock()
    ax_mock.get_legend_handles_labels.return_value = ([], [])
    mocker.patch("matplotlib.pyplot.subplots", return_value=(fig_mock, ax_mock))
    mocker.patch("hrcomparison.chart.plt.show")

    # Mock files of different formats
    mocker.patch("os.listdir", return_value=["file1.tcx", "file2.gpx", "file3.fit"])

    mock_parser = Mock()
    mock_parser.hr_values = [1, 2, 3]
    mock_parser.time_values = [
        datetime(2023, 1, 1),
        datetime(2023, 1, 2),
        datetime(2023, 1, 3),
    ]

    get_parser_mock = mocker.patch("hrcomparison.chart.get_parser", return_value=mock_parser)

    runner = CliRunner()
    result = runner.invoke(chart.compare_chart, ["."])

    assert result.exit_code == 0
    assert get_parser_mock.call_count == 3  # Should try to parse all three files


def test_output_is_saved_as_svg_in_the_folder(tmp_path, tcx_file, real_figures, monkeypatch):
    folder = tmp_path / "workouts"
    folder.mkdir()
    workout = folder / "ski.tcx"
    workout.write_bytes(Path(tcx_file).read_bytes())

    monkeypatch.chdir(tmp_path)

    result = CliRunner().invoke(chart.compare_chart, [str(folder), "-o", "my"])

    assert result.exit_code == 0, result.output
    assert list(tmp_path.iterdir()) == [folder]
    assert sorted(f.name for f in folder.iterdir()) == ["my.svg", "ski.tcx"]
    assert "<svg" in (folder / "my.svg").read_text(encoding="utf-8")


MONTH = timedelta(days=31)
START = datetime(2018, 4, 15, 7)


def _workout(start: datetime | None, seconds: tuple[int, ...] = (0, 5, 65)) -> Mock:
    times = [start and start + timedelta(seconds=s) for s in seconds]
    return Mock(time_values=times, hr_values=[100 + s for s in seconds])


@pytest.fixture
def draw(mocker, real_figures):
    """Run the command over the given workouts and return the axes it has drawn."""

    def run(workouts: dict[str, Mock], *args: str) -> Axes:
        mocker.patch("os.listdir", return_value=list(workouts))
        mocker.patch("hrcomparison.chart.plt.show")
        mocker.patch(
            "hrcomparison.chart.get_parser", side_effect=lambda f: workouts[os.path.basename(f)]
        )
        result = CliRunner().invoke(chart.compare_chart, [".", *args])
        assert result.exit_code == 0, traceback.format_exception(*result.exc_info)
        return plt.gcf().axes[0]

    return run


def _seconds(line) -> list[float]:
    return [round(day * 24 * 3600, 3) for day in line.get_xdata()]


def _clock_time(start: datetime) -> float:
    return date2num(start + datetime.now().astimezone().utcoffset())


@pytest.mark.parametrize("flag", ["-a", "--align-start"])
def test_aligned_workouts_start_together_and_keep_their_spacing(draw, flag):
    ax = draw({"april.tcx": _workout(START), "may.tcx": _workout(START + MONTH, (0, 7, 30))}, flag)

    assert [_seconds(line) for line in ax.lines] == [[0, 5, 65], [0, 7, 30]]
    assert ax.xaxis.get_major_formatter()(ax.lines[1].get_xdata()[0]) == "00:00"
    assert ax.get_xlabel() == "Time from start"


def test_aligned_ticks_fall_on_the_minutes_they_are_labelled_with(draw):
    ax = draw(
        {
            "april.tcx": _workout(START, (0, 3000, 6300)),
            "may.tcx": _workout(START + MONTH, (0, 3100, 6425)),
        },
        "-a",
    )
    ax.figure.canvas.draw()

    left, right = ax.get_xlim()
    ticks = [
        (round(tick * 24 * 3600, 3), label.get_text())
        for tick, label in zip(ax.get_xticks(), ax.get_xticklabels(), strict=True)
        if left <= tick <= right
    ]
    assert len(ticks) > 2
    assert ticks == [(s, f"{int(s // 3600):02}:{int(s % 3600 // 60):02}") for s, _ in ticks]
    assert [s % 60 for s, _ in ticks] == [0] * len(ticks)


def test_workouts_keep_clock_time_by_default(draw):
    ax = draw({"april.tcx": _workout(START), "may.tcx": _workout(START + MONTH)})

    assert [line.get_xdata()[0] for line in ax.lines] == [
        _clock_time(START),
        _clock_time(START + MONTH),
    ]
    assert ax.get_xlabel() == "Time"


def test_plot_times_applies_the_utc_offset_only_to_clock_time():
    offset = timedelta(hours=2)
    for start in (START, START.replace(tzinfo=UTC)):
        times = [start, start + timedelta(hours=1)]
        assert chart.plot_times(times, offset, align_start=False) == [
            date2num(START + timedelta(hours=2)),
            date2num(START + timedelta(hours=3)),
        ]
        assert chart.plot_times(times, offset, align_start=True) == pytest.approx([0, 1 / 24])


@pytest.mark.parametrize(
    ("args", "shift"), [(("-a",), timedelta(0)), ((), MONTH)], ids=["aligned", "clock"]
)
def test_naive_tcx_and_aware_gpx_times_share_an_axis(
    draw, tmp_path, sample_tcx_content, sample_gpx_content, args, shift
):
    (tmp_path / "april.tcx").write_text(sample_tcx_content)
    (tmp_path / "may.gpx").write_text(sample_gpx_content.replace("2018-04-15", "2018-05-16"))
    tcx = chart.get_parser(str(tmp_path / "april.tcx"))
    gpx = chart.get_parser(str(tmp_path / "may.gpx"))
    assert tcx.time_values[0].tzinfo is None
    assert gpx.time_values[0].tzinfo is not None

    first, second = draw({"april.tcx": tcx, "may.gpx": gpx}, *args).lines

    assert second.get_xdata()[0] - first.get_xdata()[0] == shift.days


@pytest.mark.parametrize("args", [(), ("-a",)], ids=["clock", "aligned"])
def test_points_without_a_timestamp_are_dropped(draw, args):
    workout = _workout(START)
    workout.time_values[0] = None

    (line,) = draw({"april.gpx": workout}, *args).lines

    assert list(line.get_ydata()) == [105, 165]
    assert line.get_xdata()[0] == (
        0 if args else pytest.approx(_clock_time(START + timedelta(seconds=5)))
    )


@pytest.mark.parametrize("args", [(), ("-a",)], ids=["clock", "aligned"])
@pytest.mark.parametrize(
    "unusable", [_workout(START, ()), _workout(None)], ids=["empty", "no-time"]
)
def test_files_without_timed_points_are_skipped(draw, args, unusable):
    ax = draw({"bad.gpx": unusable, "april.tcx": _workout(START)}, *args)

    assert [line.get_label() for line in ax.lines] == ["april"]


@pytest.mark.parametrize("args", [(), ("-a",)])
def test_points_without_a_heart_rate_are_dropped(draw, args):
    workout = _workout(START, (0, 20, 25, 30))
    workout.hr_values = [0, 120, 0, 125]

    (line,) = draw({"late_strap.fit": workout}, *args).lines

    assert list(line.get_ydata()) == [120, 125]
    first, second = _seconds(line)
    assert second - first == pytest.approx(10, abs=0.01)
    if args:
        assert first == 0


def test_files_without_any_heart_rate_are_skipped(draw):
    no_hr = _workout(START)
    no_hr.hr_values = [0, 0, 0]

    ax = draw({"no_hr.gpx": no_hr, "good.tcx": _workout(START)})

    assert [line.get_label() for line in ax.lines] == ["good"]


@pytest.mark.parametrize("args", [(), ("-a",)], ids=["clock", "aligned"])
def test_simultaneous_recordings_are_drawn_in_full(mocker, real_figures, args):
    mocker.patch("hrcomparison.chart.plt.show")

    result = CliRunner().invoke(chart.compare_chart, [str(RESOURCES / "simultaneous"), *args])

    assert result.exit_code == 0, traceback.format_exception(*result.exc_info)
    lines = {line.get_label(): line for line in plt.gcf().axes[0].lines}
    assert {label: len(line.get_xdata()) for label, line in lines.items()} == {
        "strap": 6776,
        "watch": 5509,
    }
    starts_apart = _seconds(lines["strap"])[0] - _seconds(lines["watch"])[0]
    assert starts_apart == pytest.approx(0 if args else 9, abs=0.01)
