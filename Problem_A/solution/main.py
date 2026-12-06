
import heapq
import csv
import math
import re
import sys
from collections import defaultdict
from datetime import datetime
from difflib import SequenceMatcher


# --------------------------------------------------
# 1. LOAD CSV RECORDS
# --------------------------------------------------

def load_records(file_path):
    """Load company records from a CSV file."""

    records = []

    with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        required_columns = {
            "record_id",
            "name",
            "jurisdiction",
            "city",
            "address_line",
            "incorporated",
            "registry_ref",
        }

        if not required_columns.issubset(reader.fieldnames or []):
            raise ValueError(f"Invalid CSV columns in {file_path}")

        for row in reader:
            records.append(row)

    return records


# --------------------------------------------------
# 2. NORMALIZE TEXT AND PRECOMPUTE VALUES
# --------------------------------------------------

def normalize_text(value):
    """Convert text into a consistent searchable form."""

    if not value:
        return ""

    value = value.lower().strip()
    return re.sub(r"[^a-z0-9]", "", value)


def parse_date_value(value):
    """Parse an incorporation date once during normalization."""

    if not value:
        return None

    formats = (
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%d-%m-%Y",
        "%Y/%m/%d",
        "%Y%m%d",
        "%d%m%Y",
        "%m%d%Y",
    )

    for fmt in formats:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue

    return None


def normalize_company(record):
    """Prepare normalized fields and meaningful company-name tokens."""

    raw_name = record.get("name") or ""
    raw_registry = record.get("registry_ref") or ""

    tokens = re.findall(r"[a-z0-9]+", raw_name.lower())

    stopwords = {
        "private", "limited", "ltd", "pvt",
        "inc", "incorporated", "corporation", "corp",
        "company", "co", "gmbh", "sarl", "sa",
        "plc", "llc", "bv", "nv", "pte",
        "fze", "kk", "ag", "the"
    }

    meaningful_tokens = {
        token for token in tokens
        if len(token) >= 3 and token not in stopwords
    }

    incorporated = normalize_text(record.get("incorporated"))

    return {
        "record_id": (record.get("record_id") or "").strip(),
        "name": normalize_text(raw_name),
        "name_tokens": meaningful_tokens,
        "name_sorted": " ".join(sorted(meaningful_tokens)),
        "jurisdiction": normalize_text(record.get("jurisdiction")),
        "city": normalize_text(record.get("city")),
        "address": normalize_text(record.get("address_line")),
        "incorporated": incorporated,
        "incorporated_date": parse_date_value(incorporated),
        "registry_ref": normalize_text(raw_registry),
        "registry_digits": "".join(
            ch for ch in raw_registry if ch.isdigit()
        ),
    }


def fast_similarity(text_a, text_b):
    """Fast approximate string similarity."""

    if not text_a or not text_b:
        return 0.0

    return SequenceMatcher(
        None, text_a, text_b
    ).quick_ratio()


# --------------------------------------------------
# 3. COMPANY NAME SIMILARITY
# --------------------------------------------------

def name_similarity(record_a, record_b):
    """Compare company names using token and character similarity."""

    tokens_a = record_a["name_tokens"]
    tokens_b = record_b["name_tokens"]

    if not tokens_a or not tokens_b:
        return 0.0

    intersection = len(tokens_a & tokens_b)
    union = len(tokens_a | tokens_b)

    token_score = intersection / union if union else 0.0

    character_score = fast_similarity(
        record_a["name_sorted"],
        record_b["name_sorted"]
    )

    return 0.65 * token_score + 0.35 * character_score


# --------------------------------------------------
# 4. REGISTRY REFERENCE SIMILARITY
# --------------------------------------------------

def registry_similarity(record_a, record_b):
    """Compare precomputed numeric registry references."""

    digits_a = record_a["registry_digits"]
    digits_b = record_b["registry_digits"]

    if not digits_a or not digits_b:
        return 0.0

    return 1.0 if digits_a == digits_b else 0.0


# --------------------------------------------------
# 5. JURISDICTION SIMILARITY
# --------------------------------------------------

def jurisdiction_similarity(record_a, record_b):
    """Compare company registration jurisdictions."""

    jurisdiction_a = record_a["jurisdiction"]
    jurisdiction_b = record_b["jurisdiction"]

    if not jurisdiction_a or not jurisdiction_b:
        return 0.0

    return 1.0 if jurisdiction_a == jurisdiction_b else 0.0


# --------------------------------------------------
# 6. CITY SIMILARITY
# --------------------------------------------------

def city_similarity(record_a, record_b):
    """Compare company registration cities."""

    city_a = record_a["city"]
    city_b = record_b["city"]

    if not city_a or not city_b:
        return 0.0

    return fast_similarity(city_a, city_b)


# --------------------------------------------------
# 7. ADDRESS SIMILARITY
# --------------------------------------------------

def address_similarity(record_a, record_b):
    """Compare company addresses."""

    address_a = record_a["address"]
    address_b = record_b["address"]

    if not address_a or not address_b:
        return 0.0

    return fast_similarity(address_a, address_b)


# --------------------------------------------------
# 8. INCORPORATION DATE SIMILARITY
# --------------------------------------------------

def date_similarity(record_a, record_b):
    """Compare precomputed incorporation dates."""

    date_a = record_a["incorporated_date"]
    date_b = record_b["incorporated_date"]

    if date_a is None or date_b is None:
        return 0.0

    return 1.0 if date_a == date_b else 0.0


# --------------------------------------------------
# 9. COMBINED MATCH SCORE
# --------------------------------------------------

def calculate_match_score(record_a, record_b, threshold=None):
    """Calculate weighted similarity and reject impossible matches early."""

    name_available = bool(
        record_a["name_tokens"] and record_b["name_tokens"]
    )

    registry_available = bool(
        record_a["registry_digits"] and record_b["registry_digits"]
    )

    jurisdiction_available = bool(
        record_a["jurisdiction"] and record_b["jurisdiction"]
    )

    city_available = bool(
        record_a["city"] and record_b["city"]
    )

    address_available = bool(
        record_a["address"] and record_b["address"]
    )

    date_available = bool(
        record_a["incorporated_date"] is not None
        and record_b["incorporated_date"] is not None
    )

    total_weight = (
        0.35 * name_available
        + 0.25 * registry_available
        + 0.10 * jurisdiction_available
        + 0.10 * city_available
        + 0.15 * address_available
        + 0.05 * date_available
    )

    if total_weight == 0:
        return 0.0

    name_score = (
        name_similarity(record_a, record_b)
        if name_available else 0.0
    )

    if threshold is not None:
        maximum_score = (
            0.35 * name_score
            + 0.25 * registry_available
            + 0.10 * jurisdiction_available
            + 0.10 * city_available
            + 0.15 * address_available
            + 0.05 * date_available
        )

        if maximum_score / total_weight < threshold:
            return 0.0

    total_score = 0.35 * name_score

    if registry_available:
        total_score += 0.25 * registry_similarity(record_a, record_b)

    if jurisdiction_available:
        total_score += (
            0.10 * jurisdiction_similarity(record_a, record_b)
        )

    if city_available:
        total_score += 0.10 * city_similarity(record_a, record_b)

    if address_available:
        total_score += 0.15 * address_similarity(record_a, record_b)

    if date_available:
        total_score += 0.05 * date_similarity(record_a, record_b)

    return total_score / total_weight


# --------------------------------------------------
# 10. BUILD CANDIDATE INDEXES
# --------------------------------------------------

def build_candidate_index(records_b):
    """Build indexes and precompute TF-IDF token weights."""

    name_index = defaultdict(set)
    registry_index = defaultdict(set)
    token_index = defaultdict(set)

    for record in records_b:
        record_id = record["record_id"]

        if record["name"]:
            name_index[record["name"]].add(record_id)

        registry_digits = record["registry_digits"]

        if registry_digits:
            registry_index[registry_digits].add(record_id)

        for token in record["name_tokens"]:
            token_index[token].add(record_id)

    total_b = sum(len(ids) for ids in name_index.values())

    if total_b == 0:
        total_b = 1

    token_weights = {}

    for token, matching_ids in token_index.items():
        frequency = len(matching_ids)

        token_weights[token] = (
            math.log((total_b + 1) / (frequency + 1)) + 1
        )

    return (
        name_index,
        registry_index,
        token_index,
        total_b,
        token_weights
    )


# --------------------------------------------------
# 11. TF-IDF CANDIDATE GENERATION
# --------------------------------------------------

def generate_candidates(record_a, indexes, top_k=100):
    """Generate candidates using precomputed TF-IDF weights."""

    (
        name_index,
        registry_index,
        token_index,
        total_b,
        token_weights
    ) = indexes

    scores = defaultdict(float)

    for token in record_a["name_tokens"]:

        matching_ids = token_index.get(token)

        if not matching_ids:
            continue

        weight = token_weights[token]

        for b_id in matching_ids:
            scores[b_id] += weight

    ranked = heapq.nsmallest(
        top_k,
        scores.items(),
        key=lambda item: (-item[1], item[0])
    )

    candidates = {b_id for b_id, score in ranked}

    if record_a["name"]:
        candidates.update(
            name_index.get(record_a["name"], set())
        )

    digits = record_a["registry_digits"]

    if digits:
        candidates.update(
            registry_index.get(digits, set())
        )

    return candidates


# --------------------------------------------------
# 12. MAIN MATCHING PROCESS
# --------------------------------------------------

def match_records(file_a, file_b, output_file, threshold=0.79):
    """Match records from two CSV files and write the results."""

    print("Loading input files...")

    raw_a = load_records(file_a)
    raw_b = load_records(file_b)

    print("Records in A:", len(raw_a))
    print("Records in B:", len(raw_b))

    print("Normalizing records...")

    records_a = [
        normalize_company(record) for record in raw_a
    ]

    records_b = [
        normalize_company(record) for record in raw_b
    ]

    print("Building candidate indexes...")

    indexes = build_candidate_index(records_b)

    records_b_by_id = {
        record["record_id"]: record
        for record in records_b
    }

    print("Generating and scoring candidates...")

    matches = set()
    total_candidates = 0

    for index, record_a in enumerate(records_a, start=1):

        candidate_ids = generate_candidates(
            record_a,
            indexes,
            top_k=100
        )

        total_candidates += len(candidate_ids)

        for b_id in candidate_ids:

            record_b = records_b_by_id.get(b_id)

            if record_b is None:
                continue

            score = calculate_match_score(
                record_a,
                record_b,
                threshold=threshold
            )

            if score >= threshold:
                matches.add(
                    (record_a["record_id"], b_id)
                )

        if index % 5000 == 0:
            print(f"Processed {index} A records...")

    print("Total candidates scored:", total_candidates)

    print("Writing matches...")

    with open(output_file, "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)

        for a_id, b_id in sorted(matches):
            writer.writerow([a_id, b_id])

    print("Matching completed.")
    print("Total matched pairs:", len(matches))
    print("Output file:", output_file)


# --------------------------------------------------
# 13. COMMAND-LINE ENTRY POINT
# --------------------------------------------------

def main():

    if len(sys.argv) != 4:
        print(
            "Usage: python main.py "
            "register_a.csv register_b.csv matches.csv"
        )
        sys.exit(1)

    file_a = sys.argv[1]
    file_b = sys.argv[2]
    output_file = sys.argv[3]

    match_records(
        file_a,
        file_b,
        output_file,
        threshold=0.79
    )


if __name__ == "__main__":
    main()
