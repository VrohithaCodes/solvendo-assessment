
import csv
import math
from collections import defaultdict

from solution.main import (
    load_records,
    normalize_company,
    build_candidate_index,
)

# Load records
records_a = load_records("register_a.csv")
records_b = [
    normalize_company(row)
    for row in load_records("register_b.csv")
]

# Build indexes
name_index, registry_index, token_index = build_candidate_index(records_b)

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

# Prepare sample A records
sample_records = {
    row["record_id"]: normalize_company(row)
    for row in records_a
    if row["record_id"] in sample_a_ids
}

total_b = len(records_b)


# Calculate ranked candidates
ranked_candidates = {}

for a_id, record in sample_records.items():
    scores = defaultdict(float)

    # Calculate TF-IDF-style token scores
    for token in record["name_tokens"]:
        matching_ids = token_index.get(token, set())
        frequency = len(matching_ids)

        if frequency == 0:
            continue

        weight = math.log((total_b + 1) / (frequency + 1)) + 1

        for b_id in matching_ids:
            scores[b_id] += weight

    # Rank candidates by score (highest first)
    ranked = sorted(
        scores,
        key=lambda b_id: (-scores[b_id], b_id)
    )

    # Preserve exact-name candidates
    direct = set(name_index.get(record["name"], set()))

    # Store registry candidates separately
    digits = "".join(
        ch for ch in record["registry_ref"] if ch.isdigit()
    )

    registry_candidates = (
        set(registry_index.get(digits, set()))
        if digits else set()
    )

    ranked_candidates[a_id] = (
        ranked,
        direct,
        registry_candidates
    )


# Evaluate different candidate limits
print("Top K | Candidate pairs | Correct covered | Recall")

for k in (10, 20, 30, 50, 100):
    predicted = set()

    for a_id, (ranked, direct, registry_candidates) in ranked_candidates.items():
        selected = set(ranked[:k]) | direct | registry_candidates

        for b_id in selected:
            predicted.add((a_id, b_id))

    covered = len(predicted & truth)
    recall = covered / len(truth) if truth else 0

    print(
        f"{k:5} | {len(predicted):15} | "
        f"{covered:15} | {recall:.4f}"
    )
