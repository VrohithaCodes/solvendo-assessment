
import csv

from solution.main import (
    load_records,
    normalize_company,
    build_candidate_index,
    generate_candidates,
    calculate_match_score,
)

# Load records
records_a = load_records("register_a.csv")
records_b = [
    normalize_company(row)
    for row in load_records("register_b.csv")
]

# Create B-record lookup
b_lookup = {
    record["record_id"]: record
    for record in records_b
}

# Build candidate indexes
indexes = build_candidate_index(records_b)

# Load known matches
truth = set()
sample_a_ids = set()

with open("sample_key.csv", newline="", encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        a_id = row["a_record_id"].strip()
        b_id = row["b_record_id"].strip()

        sample_a_ids.add(a_id)

        if b_id:
            truth.add((a_id, b_id))

# Evaluate candidates
predictions = {}

for raw_a in records_a:
    a_id = raw_a["record_id"]

    if a_id not in sample_a_ids:
        continue

    record_a = normalize_company(raw_a)

    candidate_ids = generate_candidates(record_a, indexes)

    for b_id in candidate_ids:
        record_b = b_lookup[b_id]

        score = calculate_match_score(record_a, record_b)

        predictions[(a_id, b_id)] = score

# Check candidate-generation coverage independently
candidate_pairs = set(predictions.keys())
candidate_covered = len(candidate_pairs & truth)

print("\nCandidate-generation diagnostics")
print("Total candidate pairs:", len(candidate_pairs))
print("Correct pairs found:", candidate_covered)
print(
    "Candidate recall:",
    round(candidate_covered / len(truth), 4)
)
# Evaluate different thresholds
print("Threshold | TP | FP | FN | Precision | Recall | F1")

for threshold in  (
    0.765, 0.770, 0.775, 0.780,
    0.785, 0.790, 0.795
):
    predicted = {
        pair
        for pair, score in predictions.items()
        if score >= threshold
    }

    tp = len(predicted & truth)
    fp = len(predicted - truth)
    fn = len(truth - predicted)

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    print(
        f"{threshold:9.2f} | {tp:2} | {fp:2} | {fn:2} | "
        f"{precision:.4f} | {recall:.4f} | {f1:.4f}"
    )
