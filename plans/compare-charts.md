# Compare charts from different periods (#3) and rebrand (#2)

Both issues have only a title, so the scope below is an interpretation. They connect because workouts from different days currently land days apart on one axis. #3 makes them comparable; #2 then describes what the tool can do.

## 1. Align timelines (#3), `src/hrcomparison/chart.py`
- Add the flag `--align-start` / `-a`, off by default. Existing commands keep showing clock time.
- When on, every chart starts at 00:00 and the X axis reads "Time from start".
- Move the time conversion at line 88 into a helper, `plot_times(times, utc_offset, align_start)`.
- Aligned: `date2num(datetime(1970, 1, 1) + (t - times[0]))`, with no UTC offset. This keeps the `%H:%M` axis and works for both naive (TCX, FIT) and timezone-aware (GPX) times.
- Drop points with no timestamp before converting, and skip files with no points left. GPX allows such points, and they would crash the conversion.
- Keep it off by default: in the two July 2025 recordings the first heart rate samples are 9 s apart, so aligning would misplace simultaneous recordings by 9 s.

## 2. Fix `--output`, same file
- I ran `-o my`, and it saved a file literally named `<unopened file 'my' wb>.svg`.
- Change the option type from `click.File("wb")` to `str`, so it saves `my.svg` in FOLDER. Correct the README, which promises a PNG in its example.

## 3. Rebrand (#2), wording only
- New tagline: "Compare heart rate charts from different devices or different workouts".
- Apply it to the README title and intro, `pyproject.toml` description and keywords, the `compare_chart` and `__init__.py` docstrings, and the `CLAUDE.md` overview.
- README: describe two uses, same workout on several devices and different workouts with `-a`. Add an example and refresh the `--help` block.
- Update the GitHub repo description with `gh repo edit` only after the maintainer approves it.

## 4. Tests, `tests/test_draw_chart.py`
- `-a` with two workouts a month apart: both start at the same X, and spacing within each is unchanged.
- No flag: times match today's output. Also cover mixed TCX and GPX times, a missing timestamp, and an empty file.
- `-o my` with real matplotlib in `tmp_path` creates exactly `my.svg`.
- Run `pytest` and `pre-commit run --all-files`, then view a real chart of the 2018 ski file against a 2025 file.

## Decisions
- **Name.** Keep `hrcomparison`, so installs, links and the article keep working.
- **What is compared.** Heart rate only. The parsers' "pace" is actually cumulative distance, so other metrics need separate work.
- **Shift control.** Align starts with one flag. Per-file offsets are out of scope.

## Delivery
- One branch, three commits (output fix, #3, #2), and a PR closing both issues. The untracked sample folders stay out.
- The maintainer runs `make ver-feature` after merging, since it tags and pushes.
