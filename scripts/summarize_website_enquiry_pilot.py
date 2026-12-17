#!/usr/bin/env python3
"""Summarize paired manual and assisted enquiry reviews from a private CSV."""

import argparse
import csv
import json
from pathlib import Path
from statistics import median


MODES = ("manual", "assisted")
COUNTS = ("active_seconds", "elapsed_seconds", "manual_actions", "crm_records", "rework")
FIELDS = {"case_id", "mode", "outcome", *COUNTS}


def read_pairs(path):
    pairs = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or set(reader.fieldnames) != FIELDS or len(reader.fieldnames) != len(FIELDS):
            raise ValueError("Use the exact pilot CSV columns documented in the measurement guide.")
        for line, row in enumerate(reader, start=2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Malformed CSV row at line {line}.")
            case_id = row["case_id"].strip()
            mode, outcome = row["mode"], row["outcome"]
            if not case_id or mode not in MODES or outcome not in {"complete", "incomplete"}:
                raise ValueError(f"Invalid case, mode or outcome at line {line}.")
            observations = pairs.setdefault(case_id, {})
            if mode in observations:
                raise ValueError(f"Duplicate case and mode at line {line}.")
            try:
                counts = {field: int(row[field]) for field in COUNTS}
            except ValueError as error:
                raise ValueError(f"Invalid integer metric at line {line}.") from error
            if min(counts.values()) < 0 or counts["active_seconds"] > counts["elapsed_seconds"]:
                raise ValueError(f"Invalid duration or count at line {line}.")
            if outcome == "complete" and counts["crm_records"] < 1:
                raise ValueError(f"Complete intake requires a verified CRM record at line {line}.")
            observations[mode] = {"outcome": outcome, **counts}
    if not pairs:
        raise ValueError("The pilot CSV contains no observations.")
    return pairs


def summarize(pairs):
    complete = [pair for pair in pairs.values() if all(
        mode in pair and pair[mode]["outcome"] == "complete" for mode in MODES)]
    result = {
        "cases_recorded": len(pairs),
        "paired_completed_cases": len(complete),
        "excluded_from_timing": len(pairs) - len(complete),
        "by_mode": {},
    }
    for mode in MODES:
        observations = [pair[mode] for pair in pairs.values() if mode in pair]
        result["by_mode"][mode] = {
            "observed_cases": len(observations),
            "incomplete_cases": sum(row["outcome"] != "complete" for row in observations),
            "median_active_seconds": median(pair[mode]["active_seconds"] for pair in complete) if complete else None,
            "median_elapsed_seconds": median(pair[mode]["elapsed_seconds"] for pair in complete) if complete else None,
            "manual_actions": sum(row["manual_actions"] for row in observations),
            "extra_crm_records": sum(max(0, row["crm_records"] - 1) for row in observations),
            "rework_actions": sum(row["rework"] for row in observations),
        }
    result["median_paired_active_seconds_saved"] = median(
        pair["manual"]["active_seconds"] - pair["assisted"]["active_seconds"]
        for pair in complete
    ) if complete else None
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observations", type=Path)
    parser.add_argument("--evidence-kind", choices=("synthetic", "authorized-pilot"), required=True)
    args = parser.parse_args()
    try:
        report = summarize(read_pairs(args.observations))
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    print(json.dumps({"reported_evidence_kind": args.evidence_kind, **report}, indent=2))


if __name__ == "__main__":
    main()
