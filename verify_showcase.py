"""Check the exported evidence offline, without importing the research pipeline."""
import csv
import hashlib
import json
import struct
from collections import Counter
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEMO = ROOT / "stage9_browser_demo"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def table(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def verify_files():
    entries = (ROOT / "SHA256SUMS").read_text("utf-8").splitlines()
    for line in entries:
        digest, name = line.split("  ", 1)
        path = (ROOT / name).resolve()
        require(path.is_relative_to(ROOT), "Invalid path")
        require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, name)
    print(f"File hashes matched: {len(entries)}")


def verify_browser():
    rows = table(DEMO / "summary_case1.csv")
    require(len(rows) == len({r["opaque"] for r in rows}) == 37, "Trace count")
    remaining = set(product("012", "AB", ["aligned", "cut"], "123"))
    totals = Counter()
    for row in rows:
        require(row["leak_audit"] == "PASS" and 0 <= float(row["max_css_px"]) <= 1, "Audit")
        arm, world, part, rep = (row[k] for k in ("arm", "world", "partition", "repeat"))
        left = json.loads(row["left"])
        if rep == "0":
            require((arm, world, part) == ("0", "B", "cut") and left == [3, 5], "Calibration")
            require(row["reason"] == "calibration_fault_off" and row["Q_proj"] == "N/A", "Control")
            continue
        remaining.remove((arm, world, part, rep))
        require(left == ([2, 2] if part == "aligned" else [5, 3]), "Visible counts")
        expected = "PASS"
        if part == "cut":
            expected = {"A": "PASS", "B": "FAIL"}[world] if arm == "2" else "UNKNOWN"
        require(row["Q_cons"] == "PASS" and row["Q_proj"] == expected, row["opaque"])
        require(row["overall"] == ("FAIL" if expected == "FAIL" else "UNKNOWN"), "Overall")
        totals[expected] += 1
    require(not remaining and totals == {"PASS": 21, "UNKNOWN": 12, "FAIL": 3}, "Matrix")
    index = json.loads((DEMO / "teaser.json").read_text("utf-8"))
    photos = []
    for name, origin, (arm, world) in zip(index["panels"], index["source_panels"],
                                          ["0A", "0B", "1B", "2B"], strict=True):
        require(name == f"arm{arm}_world{world}.png", name)
        require(any(r["arm"] == arm and r["world"] == world and r["partition"] == "cut"
                    and r["repeat"] == "1" and origin == f"public/{r['opaque']}/cell0/screen.png"
                    for r in rows), origin)
        b = (DEMO / name).read_bytes()
        require(b[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", b[16:24]) == (2880, 1920), name)
        photos.append(b)
    require(photos[0] == photos[1] and len(set(photos)) == 3, "Image comparison")
    print("36/36 expected trace verdicts, calibration (3, 5), four images verified")


def verify_theory():
    rows = table(ROOT / "theory/unknown_decomposition.csv")
    require(sum(int(r["n"]) for r in rows) == 36612, "Display count")
    causes = Counter()
    for row in rows:
        require(int(row["n"]) == sum(int(row[k]) for k in ("passed", "failed", "unknown")), "Row")
        causes[row["cause"]] += int(row["unknown"])
    require(causes == Counter(observation_mixed=8019, projection_loss=3235, conservative=3294), "Causes")
    specs = table(ROOT / "theory/materialization_audit.csv")
    require(Counter(r["fixed_ui_status"] for r in specs) == Counter(
        already_mounted=4, materialized_pass=3, multi_edge_not_materialized=2,
        materialization_blocked_by_where=1, infeasible_fixed_ui=1), "Materialization")
    print("14,548 unknowns across 36,612 checks, 11 specification records")


if __name__ == "__main__":
    verify_files()
    verify_browser()
    verify_theory()
    print("SHOWCASE PASS")
