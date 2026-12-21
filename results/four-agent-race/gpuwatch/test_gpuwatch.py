"""
tests/test_gpuwatch.py

Reviewer/tester pytest suite for gpuwatch.

All NVML interaction is mocked by replacing gpuwatch.pynvml with a fake
module object, per team convention. The suite covers:
  * read_sample: shape, unit conversions, error propagation
  * log_loop: CSV output, interval/sleep behaviour, graceful stop
  * summarize: maths (avg/max), round-trip, missing-file errors
  * main: end-to-end logging, --summary, missing-GPU failure path
"""

import csv
import os
import time
from types import SimpleNamespace

import pytest

import gpuwatch
from gpuwatch import read_sample, log_loop, summarize, main


# --------------------------------------------------------------------------
# Fake pynvml module
# --------------------------------------------------------------------------

class NVMLError(Exception):
    """Stand-in for pynvml.NVMLError."""


class FakeNVMLModule:
    """Mimics the subset of pynvml that gpuwatch is expected to call."""

    NVML_TEMPERATURE_GPU = 0

    def __init__(self):
        self.init_error = None            # set to raise on nvmlInit()
        self.power_mw = 12_345            # 12.345 W
        self.temp_c = 67
        # 1_048_576_000 bytes ~= 1000 MiB ~= 1048.576 MB (see ambiguity note)
        self.used_bytes = 1_048_576_000
        self.total_bytes = 8 * 1024 ** 3
        self.error_on_get = False         # set to make device getters raise
        self.init_calls = 0
        self.shutdown_calls = 0

    def _guard(self):
        if self.error_on_get:
            raise NVMLError("unknown error")

    def nvmlInit(self):
        self.init_calls += 1
        if self.init_error is not None:
            raise self.init_error

    def nvmlShutdown(self):
        self.shutdown_calls += 1

    def nvmlDeviceGetCount(self):
        self._guard()
        return 1

    def nvmlDeviceGetHandleByIndex(self, index):
        self._guard()
        return SimpleNamespace(index=index)

    def nvmlDeviceGetPowerUsage(self, handle):
        self._guard()
        return self.power_mw

    def nvmlDeviceGetTemperature(self, handle, sensor):
        self._guard()
        return self.temp_c

    def nvmlDeviceGetMemoryInfo(self, handle):
        self._guard()
        return SimpleNamespace(used=self.used_bytes,
                               total=self.total_bytes,
                               free=self.total_bytes - self.used_bytes)


@pytest.fixture
def fake_nvml(monkeypatch):
    """Install the fake pynvml as gpuwatch.pynvml."""
    fake = FakeNVMLModule()
    fake.NVMLError = NVMLError
    monkeypatch.setattr(gpuwatch, "pynvml", fake)
    return fake


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

REQUIRED_KEYS = {"ts", "power_w", "temp_c", "vram_used_mb"}

SUMMARY_KEYS = {"samples", "avg_power_w", "max_power_w",
                "max_temp_c", "max_vram_used_mb"}


def write_log(path, rows):
    """rows: list of dicts with the four sample keys."""
    with open(path, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["ts", "power_w",
                                                "temp_c", "vram_used_mb"])
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


# --------------------------------------------------------------------------
# read_sample
# --------------------------------------------------------------------------

def test_read_sample_has_required_keys(fake_nvml):
    fake_nvml.nvmlInit()
    handle = fake_nvml.nvmlDeviceGetHandleByIndex(0)
    sample = read_sample(handle)

    assert set(sample.keys()) == REQUIRED_KEYS
    assert isinstance(sample["ts"], (int, float))
    assert isinstance(sample["power_w"], float)
    assert isinstance(sample["temp_c"], (int, float))
    assert isinstance(sample["vram_used_mb"], (int, float))


def test_read_sample_converts_power_milliwatts_to_watts(fake_nvml):
    fake_nvml.power_mw = 150_000  # 150 W
    fake_nvml.nvmlInit()
    handle = fake_nvml.nvmlDeviceGetHandleByIndex(0)
    sample = read_sample(handle)

    assert sample["power_w"] == pytest.approx(150.0, rel=1e-6)


def test_read_sample_converts_vram_bytes_to_mb(fake_nvml):
    # 1_048_576_000 bytes is ~1000 MiB / ~1048.6 MB; accept either so the
    # test doesn't pin down an ambiguity, but catch e.g. GB or raw bytes.
    fake_nvml.nvmlInit()
    handle = fake_nvml.nvmlDeviceGetHandleByIndex(0)
    sample = read_sample(handle)

    assert 990.0 <= sample["vram_used_mb"] <= 1060.0


def test_read_sample_temperature_passthrough(fake_nvml):
    fake_nvml.temp_c = 81
    fake_nvml.nvmlInit()
    handle = fake_nvml.nvmlDeviceGetHandleByIndex(0)
    sample = read_sample(handle)

    assert sample["temp_c"] == 81


def test_read_sample_propagates_nvml_errors(fake_nvml):
    fake_nvml.nvmlInit()
    handle = fake_nvml.nvmlDeviceGetHandleByIndex(0)
    fake_nvml.error_on_get = True

    with pytest.raises(NVMLError):
        read_sample(handle)


# --------------------------------------------------------------------------
# log_loop
# --------------------------------------------------------------------------

def test_log_loop_writes_header_and_exact_row_count(fake_nvml, tmp_path):
    out = tmp_path / "log.csv"
    log_loop(str(out), interval=1.0, count=5)

    with open(out, newline="") as fh:
        rows = list(csv.DictReader(fh))

    assert len(rows) == 5
    assert set(rows[0].keys()) >= REQUIRED_KEYS


def test_log_loop_values_match_mocked_gpu(fake_nvml, tmp_path):
    fake_nvml.power_mw = 42_000
    fake_nvml.temp_c = 55
    out = tmp_path / "log.csv"
    log_loop(str(out), interval=1.0, count=3)

    with open(out, newline="") as fh:
        rows = list(csv.DictReader(fh))

    for row in rows:
        assert float(row["power_w"]) == pytest.approx(42.0, rel=1e-6)
        assert float(row["temp_c"]) == pytest.approx(55.0)


def test_log_loop_respects_interval_via_sleep(fake_nvml, tmp_path, monkeypatch):
    slept = []
    real_sleep = time.sleep
    monkeypatch.setattr(time, "sleep", lambda s: (slept.append(s),
                                                  real_sleep(0)))
    out = tmp_path / "log.csv"
    log_loop(str(out), interval=0.25, count=3)

    # sleep must be called with the requested interval (count-1 or count
    # times is implementation detail; assert it was used at all)
    assert slept, "log_loop must sleep between samples"
    assert all(s == pytest.approx(0.25) for s in slept)


def test_log_loop_count_none_stops_gracefully(fake_nvml, tmp_path, monkeypatch):
    """count=None must run until interrupted, and the file must be written."""
    calls = {"n": 0}

    def fake_sleep(_):
        calls["n"] += 1
        if calls["n"] >= 4:
            raise KeyboardInterrupt

    monkeypatch.setattr(time, "sleep", fake_sleep)
    out = tmp_path / "log.csv"

    try:
        log_loop(str(out), interval=1.0, count=None)
    except (KeyboardInterrupt, SystemExit):
        pass  # either propagating or catching internally is acceptable here

    with open(out, newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert 1 <= len(rows) <= 5  # some samples were persisted before stop


# --------------------------------------------------------------------------
# summarize
# --------------------------------------------------------------------------

def test_summarize_computes_avg_and_maxes(tmp_path):
    path = tmp_path / "log.csv"
    write_log(path, [
        {"ts": 1.0, "power_w": 10.0, "temp_c": 50.0, "vram_used_mb": 100.0},
        {"ts": 2.0, "power_w": 20.0, "temp_c": 60.0, "vram_used_mb": 300.0},
        {"ts": 3.0, "power_w": 30.0, "temp_c": 55.0, "vram_used_mb": 200.0},
    ])

    s = summarize(str(path))

    assert set(s.keys()) == SUMMARY_KEYS
    assert s["samples"] == 3
    assert s["avg_power_w"] == pytest.approx(20.0, rel=1e-6)
    assert s["max_power_w"] == pytest.approx(30.0)
    assert s["max_temp_c"] == pytest.approx(60.0)
    assert s["max_vram_used_mb"] == pytest.approx(300.0)


def test_summarize_single_sample_equals_that_sample(tmp_path):
    path = tmp_path / "log.csv"
    write_log(path, [
        {"ts": 1.0, "power_w": 7.5, "temp_c": 41.0, "vram_used_mb": 512.0},
    ])

    s = summarize(str(path))

    assert s["samples"] == 1
    assert s["avg_power_w"] == pytest.approx(7.5)
    assert s["max_power_w"] == pytest.approx(7.5)
    assert s["max_temp_c"] == pytest.approx(41.0)
    assert s["max_vram_used_mb"] == pytest.approx(512.0)


def test_summarize_round_trips_log_loop_output(fake_nvml, tmp_path):
    out = tmp_path / "log.csv"
    log_loop(str(out), interval=1.0, count=4)
    s = summarize(str(out))

    assert s["samples"] == 4
    assert s["avg_power_w"] == pytest.approx(12.345, rel=1e-3)
    assert s["max_temp_c"] == pytest.approx(67)


def test_summarize_missing_file_raises_cleanly(tmp_path):
    path = tmp_path / "nope.csv"

    with pytest.raises((FileNotFoundError, SystemExit)) as exc_info:
        summarize(str(path))

    if isinstance(exc_info.value, SystemExit):
        assert exc_info.value.code != 0


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------

def test_main_logs_end_to_end(fake_nvml, tmp_path, monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda _: None)
    out = tmp_path / "log.csv"

    result = main(["--out", str(out), "--count", "3", "--interval", "1.0"])
    if result is not None:  # main may return 0 or None
        assert result == 0

    with open(out, newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 3


def test_main_summary_flag_prints_summary(fake_nvml, tmp_path, capsys):
    path = tmp_path / "log.csv"
    write_log(path, [
        {"ts": 1.0, "power_w": 10.0, "temp_c": 50.0, "vram_used_mb": 100.0},
        {"ts": 2.0, "power_w": 30.0, "temp_c": 70.0, "vram_used_mb": 400.0},
    ])

    result = main(["--summary", str(path)])
    if result is not None:
        assert result == 0

    printed = capsys.readouterr().out
    assert "20.0" in printed                           # avg
    assert "70" in printed                            # max temp


def test_main_missing_gpu_reports_error(fake_nvml, tmp_path, capsys):
    fake_nvml.init_error = NVMLError("No NVML devices supported")
    out = tmp_path / "log.csv"

    with pytest.raises((SystemExit, RuntimeError)) as exc_info:
        main(["--out", str(out), "--count", "1"])

    if isinstance(exc_info.value, SystemExit):
        assert exc_info.value.code != 0

    # user-facing diagnostic must mention the problem somehow
    captured = capsys.readouterr()
    combined = (captured.err + captured.out + str(exc_info.value)).lower()
    assert "nvml" in combined or "gpu" in combined


def test_main_summary_missing_file_reports_error(fake_nvml, tmp_path, capsys):
    path = tmp_path / "does-not-exist.csv"

    with pytest.raises((SystemExit, FileNotFoundError)) as exc_info:
        main(["--summary", str(path)])

    if isinstance(exc_info.value, SystemExit):
        assert exc_info.value.code != 0
