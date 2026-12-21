"""gpuwatch - log an NVIDIA GPU's power, temperature and VRAM every second."""
import argparse
import csv
import json
import sys
import time
from datetime import datetime

import pynvml

CSV_FIELDS = ["ts", "power_w", "temp_c", "vram_used_mb"]


def read_sample(handle):
    """Read one sample from NVML. Returns dict with ts, power_w, temp_c,
    vram_used_mb. `ts` is an epoch timestamp (seconds since the epoch)."""
    return {
        "ts": round(time.time(), 3),
        "power_w": pynvml.nvmlDeviceGetPowerUsage(handle) / 1000.0,
        "temp_c": pynvml.nvmlDeviceGetTemperature(
            handle, pynvml.NVML_TEMPERATURE_GPU
        ),
        "vram_used_mb": pynvml.nvmlDeviceGetMemoryInfo(handle).used / (1024 * 1024),
    }


def log_loop(csv_path, interval=1.0, count=None):
    """Sample the GPU every `interval` seconds, writing rows to csv_path.

    Stops after `count` samples if count is not None; otherwise runs forever.
    Returns the number of samples logged.
    """
    pynvml.nvmlInit()
    try:
        handle = pynvml.nvmlDeviceGetHandleByIndex(0)
        logged = 0
        with open(csv_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
            writer.writeheader()
            while count is None or logged < count:
                writer.writerow(read_sample(handle))
                f.flush()
                logged += 1
                if count is None or logged < count:
                    time.sleep(interval)
        return logged
    finally:
        pynvml.nvmlShutdown()


def summarize(csv_path):
    """Summarize a logged CSV. Returns dict with samples, avg_power_w,
    max_power_w, max_temp_c, max_vram_used_mb."""
    powers, temps, vrams = [], [], []
    with open(csv_path, newline="") as f:
        for row in csv.DictReader(f):
            powers.append(float(row["power_w"]))
            temps.append(float(row["temp_c"]))
            vrams.append(float(row["vram_used_mb"]))

    if not powers:
        return {
            "samples": 0,
            "avg_power_w": 0.0,
            "max_power_w": 0.0,
            "max_temp_c": 0.0,
            "max_vram_used_mb": 0.0,
        }

    return {
        "samples": len(powers),
        "avg_power_w": round(sum(powers) / len(powers), 2),
        "max_power_w": round(max(powers), 2),
        "max_temp_c": max(temps),
        "max_vram_used_mb": round(max(vrams), 2),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="gpuwatch",
        description="Log NVIDIA GPU power, temperature and VRAM usage.",
    )
    parser.add_argument("--out", default="gpuwatch.csv",
                        help="CSV output path (default: gpuwatch.csv)")
    parser.add_argument("--interval", type=float, default=1.0,
                        help="Seconds between samples (default: 1.0)")
    parser.add_argument("--count", type=int, default=None,
                        help="Number of samples to log (default: run forever)")
    parser.add_argument("--summary", metavar="CSV", default=None,
                        help="Print a daily summary of CSV and exit")
    args = parser.parse_args(argv)

    if args.summary:
        print(json.dumps(summarize(args.summary)))
        return 0

    try:
        n = log_loop(args.out, interval=args.interval, count=args.count)
    except pynvml.NVMLError as exc:
        print(f"gpuwatch: NVML/GPU error: {exc}", file=sys.stderr)
        raise SystemExit(1)
    print(f"Logged {n} samples to {args.out}")
    print(json.dumps(summarize(args.out)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
