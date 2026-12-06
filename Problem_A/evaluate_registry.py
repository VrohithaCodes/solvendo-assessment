
import csv
import re

from solution.main import load_records

records_a = load_records("register_a.csv")
records_b = load_records("register_b.csv")

a_map = {r["record_id"]: r for r in records_a}
b_map = {r["record_id"]: r for r in records_b}


def registry_digits(value):
    return re.sub(r"\D", "", value or "")


known_pairs = set()

with open("sample_key.csv", newline="", encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        if row["b_record_id"]:
            known_pairs.add((
                row["a_record_id"],
                row["b_record_id"]
            ))

covered = 0
valid = 0

for a_id, b_id in known_pairs:
    a_ref = registry_digits(a_map[a_id]["registry_ref"])
    b_ref = registry_digits(b_map[b_id]["registry_ref"])

    if a_ref and b_ref:
        valid += 1

        if a_ref == b_ref:
            covered += 1

print("Known pairs:", len(known_pairs))
print("Pairs with both registry references:", valid)
print("Pairs with matching registry digits:", covered)
print(
    "Registry coverage among available references:",
    round(covered / valid, 4) if valid else 0
)
