import struct
from datetime import datetime, timedelta

import pytest
from fitparse.records import Crc

from hrcomparison.activity_parser import get_parser
from hrcomparison.fit import FITParser
from hrcomparison.gpx import GPXParser
from hrcomparison.tcx import TCXParser
from tests.conftest import RESOURCES


def test_tcx(tcx_file):
    tcx = TCXParser(tcx_file)
    assert tcx.hr_max == 160
    assert tcx.distance == 17524.94921875
    assert tcx.duration == 6238.0

    assert tcx.hr_avg == 137.33280632411066
    assert tcx.latitude == 60.17921760678291
    assert tcx.longitude == 30.538074485957623
    assert tcx.pace_avg == "05:55"
    assert tcx.hr_min == 59
    assert tcx.calories == 797
    assert tcx.distance_units == "meters"
    assert isinstance(tcx.pace, list)
    assert tcx.completed_at == "2018-04-15T07:45:02.000Z"
    assert tcx.activity_type == "other"


def test_gpx_parser_basic(gpx_file):
    parser = GPXParser(gpx_file)
    assert len(parser.time_values) == 2
    assert len(parser.hr_values) == 2
    assert parser.hr_values == [140, 145]
    assert parser.hr_max == 145
    assert parser.hr_min == 140
    assert parser.hr_avg == 142.5
    assert parser.latitude == pytest.approx(60.17921760)
    assert parser.longitude == pytest.approx(30.53807448)
    assert parser.activity_type == "other"
    assert isinstance(parser.completed_at, datetime)
    assert parser.distance > 0  # Should be calculated from coordinates
    assert parser.duration == 10.0  # 10 seconds between points
    assert isinstance(parser.pace, list)
    assert parser.calories == 0  # GPX doesn't include calories
    assert parser.distance_units == "meters"
    assert isinstance(parser.pace_avg, str)


def test_fit_parser_basic(fit_file):
    parser = FITParser(fit_file)
    assert len(parser.time_values) == 3
    assert len(parser.hr_values) == 3
    assert parser.hr_values == [140, 141, 142]
    assert parser.hr_max == 142
    assert parser.hr_min == 140
    assert parser.hr_avg == 141
    assert parser.latitude == pytest.approx(60.17921760)
    assert parser.longitude == pytest.approx(30.53807448)
    assert parser.activity_type == "running"
    assert isinstance(parser.completed_at, datetime)
    assert parser.calories == 500
    assert parser.distance == 200  # Last distance value
    assert parser.duration == 2.0  # 2 seconds between first and last point
    assert isinstance(parser.pace, list)
    assert parser.distance_units == "meters"
    assert isinstance(parser.pace_avg, str)


def test_get_parser_tcx(tcx_file):
    parser = get_parser(tcx_file)
    assert isinstance(parser, TCXParser)


def test_get_parser_gpx(gpx_file):
    parser = get_parser(gpx_file)
    assert isinstance(parser, GPXParser)


def test_get_parser_fit(fit_file):
    parser = get_parser(fit_file)
    assert isinstance(parser, FITParser)


def test_get_parser_invalid():
    with pytest.raises(ValueError):
        get_parser("test.invalid")


def test_get_parser_invalid_additional():
    for ext in ["jpg", "txt", "pdf"]:
        with pytest.raises(ValueError):
            get_parser(f"test.{ext}")


def test_tcx_parser_no_heartrate(tmp_path):
    content = """<?xml version="1.0" encoding="UTF-8"?>
<TrainingCenterDatabase xmlns="http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2">
    <Activities>
        <Activity Sport="Other">
            <Lap>
                <TotalTimeSeconds>100</TotalTimeSeconds>
                <Track>
                    <Trackpoint>
                        <Time>2018-04-15T07:00:00Z</Time>
                    </Trackpoint>
                </Track>
            </Lap>
        </Activity>
    </Activities>
</TrainingCenterDatabase>"""
    tcx_path = tmp_path / "no_hr.tcx"
    tcx_path.write_text(content)
    parser = TCXParser(str(tcx_path))
    assert parser.hr_max == 0
    assert parser.hr_min == 0
    assert parser.hr_avg == 0
    assert len(parser.hr_values) == 0  # Should skip trackpoints without HR data


def test_tcx_parser_mixed_heartrate_data(tmp_path):
    """Test that parser skips trackpoints without HR data and keeps only valid HR values"""
    content = """<?xml version="1.0" encoding="UTF-8"?>
<TrainingCenterDatabase xmlns="http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2">
    <Activities>
        <Activity Sport="Other">
            <Lap>
                <TotalTimeSeconds>100</TotalTimeSeconds>
                <Calories>50</Calories>
                <Track>
                    <Trackpoint>
                        <Time>2018-04-15T07:00:00Z</Time>
                        <HeartRateBpm><Value>120</Value></HeartRateBpm>
                    </Trackpoint>
                    <Trackpoint>
                        <Time>2018-04-15T07:00:01Z</Time>
                    </Trackpoint>
                    <Trackpoint>
                        <Time>2018-04-15T07:00:02Z</Time>
                        <HeartRateBpm><Value>125</Value></HeartRateBpm>
                    </Trackpoint>
                </Track>
            </Lap>
        </Activity>
    </Activities>
</TrainingCenterDatabase>"""
    tcx_path = tmp_path / "mixed_hr.tcx"
    tcx_path.write_text(content)
    parser = TCXParser(str(tcx_path))

    # Should only have 2 HR values (120, 125) and skip the trackpoint without HR
    assert len(parser.hr_values) == 2
    assert parser.hr_values == [120, 125]
    assert len(parser.time_values) == 2  # Should also skip the time for trackpoint without HR
    assert 0 not in parser.hr_values  # Should never contain 0 values from missing HR data
    assert parser.hr_min == 120
    assert parser.hr_max == 125
    assert parser.hr_avg == 122.5


def test_gpx_parser_no_heartrate(tmp_path):
    content = """<?xml version="1.0" encoding="UTF-8"?>
<gpx version="1.1">
  <trk>
    <trkseg>
      <trkpt lat="60.17921760" lon="30.53807448">
        <time>2018-04-15T07:00:00Z</time>
      </trkpt>
    </trkseg>
  </trk>
</gpx>"""
    gpx_path = tmp_path / "no_hr.gpx"
    gpx_path.write_text(content)
    parser = GPXParser(str(gpx_path))
    assert parser.hr_max == 0
    assert parser.hr_min == 0
    assert parser.hr_avg == 0


def test_tcx_parser_reads_every_track_of_a_lap(tmp_path):
    def track(*points):
        return (
            "<Track>"
            + "".join(
                f"<Trackpoint><Time>2018-04-15T07:{minute:02}:00Z</Time>"
                f"<HeartRateBpm><Value>{hr}</Value></HeartRateBpm></Trackpoint>"
                for minute, hr in points
            )
            + "</Track>"
        )

    path = tmp_path / "paused.tcx"
    path.write_text(
        '<TrainingCenterDatabase xmlns="http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2">'
        '<Activities><Activity Sport="Running">'
        f"<Lap>{track((0, 120), (1, 125))}<Track/>{track((10, 130), (11, 135))}</Lap>"
        "</Activity></Activities></TrainingCenterDatabase>"
    )

    parser = TCXParser(str(path))

    assert parser.hr_values == [120, 125, 130, 135]
    assert [t.minute for t in parser.time_values] == [0, 1, 10, 11]
    assert parser.completed_at == "2018-04-15T07:11:00Z"


def _fit_message(local_type, global_type, fields, rows):
    definition = struct.pack("<BBBHB", 0x40 | local_type, 0, 0, global_type, len(fields))
    definition += b"".join(
        struct.pack("<BBB", number, struct.calcsize(code), base) for number, code, base in fields
    )
    layout = "<B" + "".join(code for _, code, _ in fields)
    return definition + b"".join(struct.pack(layout, local_type, *row) for row in rows)


def test_fit_parser_reads_binary_file(tmp_path):
    start = datetime(2018, 4, 15, 7)
    timestamp = int((start - datetime(1989, 12, 31)).total_seconds())
    no_hr, no_distance = 0xFF, 0xFFFFFFFF
    body = _fit_message(
        0,
        20,  # record
        [(253, "I", 0x86), (3, "B", 0x02), (5, "I", 0x86)],
        [
            (timestamp, 140, 0),
            (timestamp + 1, no_hr, no_distance),
            (timestamp + 2, 142, 1000),
        ],
    ) + _fit_message(1, 18, [(5, "B", 0x00), (11, "H", 0x84)], [(1, 500)])  # session
    header = struct.pack("<BBHI4s", 12, 0x10, 2100, len(body), b".FIT")
    path = tmp_path / "real.fit"
    path.write_bytes(header + body + struct.pack("<H", Crc.calculate(header + body)))

    parser = FITParser(str(path))

    assert parser.time_values == [start + timedelta(seconds=s) for s in range(3)]
    assert parser.hr_values == [140, 0, 142]
    assert parser.distance == 10
    assert parser.calories == 500
    assert parser.activity_type == "running"


def test_tcx_recording_with_a_paused_lap_has_no_gap():
    times = TCXParser(str(RESOURCES / "simultaneous/strap.tcx")).time_values

    assert len(times) == 6776
    assert max(b - a for a, b in zip(times, times[1:])) <= timedelta(seconds=3)


@pytest.mark.parametrize(
    "recording, with_hr", [("missing_hr/watch.tcx", 6057), ("simultaneous/watch.tcx", 5509)]
)
def test_tcx_recording_with_missing_heart_rates_has_no_zeros(recording, with_hr):
    parser = TCXParser(str(RESOURCES / recording))

    assert len(parser.hr_values) == len(parser.time_values) == with_hr
    assert min(parser.hr_values) > 0
