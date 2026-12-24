#!/usr/bin/env python3
"""Prepare the supplied CSV files for the Cassandra restaurant lab."""

import argparse
import csv
from pathlib import Path


INSPECTION_OUTPUT_HEADER = (
    "restaurant_id",
    "inspection_date",
    "violation_code",
    "violation_description",
    "critical_flag",
    "score",
    "grade",
    "source_row_id",
)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--restaurants", type=Path, default=Path("restaurants.csv"))
    parser.add_argument(
        "--inspections",
        type=Path,
        default=Path("restaurants_inspections.csv"),
        help="Extracted inspection CSV; the source file has no header row.",
    )
    parser.add_argument(
        "--inspection-output",
        type=Path,
        default=Path("restaurants_inspections_load.csv"),
    )
    parser.add_argument(
        "--grade-a-output",
        type=Path,
        default=Path("restaurants_by_grade_a.csv"),
    )
    return parser.parse_args()


def prepare_inspections(source_path, output_path):
    grade_a_ids = set()
    score_over_30 = 0
    score_over_30_with_grade = 0
    inspection_rows = 0

    with source_path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source)
        with output_path.open("w", encoding="utf-8", newline="") as target:
            writer = csv.writer(target)
            writer.writerow(INSPECTION_OUTPUT_HEADER)

            for inspection_rows, row in enumerate(reader, start=1):
                if len(row) != 7:
                    raise ValueError(
                        f"{source_path}: record {inspection_rows} has "
                        f"{len(row)} fields; expected 7"
                    )

                restaurant_id, date, code, description, critical, score, grade = row
                restaurant_id = restaurant_id.strip()
                grade = grade.strip()
                score = score.strip()

                if grade == "A":
                    grade_a_ids.add(restaurant_id)

                if score:
                    try:
                        numeric_score = int(score)
                    except ValueError as error:
                        raise ValueError(
                            f"{source_path}: invalid score at record {inspection_rows}: "
                            f"{score!r}"
                        ) from error
                    if numeric_score > 30:
                        score_over_30 += 1
                        if grade:
                            score_over_30_with_grade += 1

                writer.writerow(
                    (
                        restaurant_id,
                        date.strip(),
                        code,
                        description,
                        critical,
                        score,
                        grade,
                        inspection_rows,
                    )
                )

    return grade_a_ids, inspection_rows, score_over_30, score_over_30_with_grade


def write_grade_a_restaurants(source_path, output_path, grade_a_ids):
    written = 0
    with source_path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source)
        with output_path.open("w", encoding="utf-8", newline="") as target:
            writer = csv.writer(target)
            writer.writerow(("grade", "restaurant_id", "restaurant_name"))

            for record_number, row in enumerate(reader, start=1):
                if len(row) != 8:
                    raise ValueError(
                        f"{source_path}: record {record_number} has "
                        f"{len(row)} fields; expected 8"
                    )
                restaurant_id, name = row[0].strip(), row[1]
                if restaurant_id in grade_a_ids:
                    writer.writerow(("A", restaurant_id, name))
                    written += 1
    return written


def main():
    args = parse_args()
    for path in (args.restaurants, args.inspections):
        if not path.is_file():
            raise FileNotFoundError(f"Required input file not found: {path}")

    grade_a_ids, inspection_rows, over_30, over_30_with_grade = (
        prepare_inspections(args.inspections, args.inspection_output)
    )
    grade_a_rows = write_grade_a_restaurants(
        args.restaurants, args.grade_a_output, grade_a_ids
    )

    print(f"Inspection rows prepared: {inspection_rows}")
    print(f"Score > 30, all rows: {over_30}")
    print(f"Score > 30, grade present: {over_30_with_grade}")
    print(f"Restaurants with at least one A grade: {grade_a_rows}")
    print(f"Prepared inspection CSV: {args.inspection_output}")
    print(f"Grade-A restaurant CSV: {args.grade_a_output}")


if __name__ == "__main__":
    main()
