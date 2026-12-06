# Problem A – Company Record Matching

## Overview

This project matches company records across two CSV datasets containing potentially inconsistent company information.

The solution uses Python to normalize company names, generate candidate records, calculate similarity scores, and identify likely matches.

## Requirements

- Python 3
- No external Python packages required
- No internet connection required

The implementation uses Python standard-library modules only.

## Project Structure

```text
Problem_A/
├── solution/
│   └── main.py
├── run.sh
├── claims.json
├── matches.csv
├── check_format.py
├── evaluate_candidates.py
├── evaluate_registry.py
└── evaluate_scoring.py
```

## Execution

Make the script executable:

```bash
chmod +x run.sh
```

Run the matching program:

```bash
./run.sh register_a.csv register_b.csv matches.csv
```

The two input CSV files must be available at the paths supplied to the script.

## Output

The program generates `matches.csv` containing:

- Two columns per row
- No header row
- First column: A record ID
- Second column: B record ID

## Matching Methodology

1. Normalize company names and relevant record fields.
2. Generate candidate records using name tokens and registry references.
3. Calculate similarity using available company attributes.
4. Combine the available feature scores using weighted scoring.
5. Apply a matching threshold to select likely matches.

## Evaluation

The supplied sample key was used to evaluate candidate generation and matching performance.

Expected evaluation metrics are documented in `claims.json`.

The format checker validates output structure and uniqueness. It does not establish whether individual matches are correct.

## Offline Compatibility

The solution does not require API calls, external services, downloaded models, or third-party Python packages.

It is designed to run in an offline Python environment. Runtime should be verified on the target Linux environment separately.