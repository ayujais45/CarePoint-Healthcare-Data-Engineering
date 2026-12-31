from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

CORRECTED = ROOT / "data" / "processed" / "mission_f_corrected"
QUARANTINE = ROOT / "data" / "quarantine" / "mission_f" / "remediation"
ISSUES_FILE = ROOT / "reports" / "mission_f" / "data_quality_issues.csv"

print("=" * 65)
print("CAREPOINT - CASCADING FOREIGN-KEY QUARANTINE")
print("=" * 65)

issues = pd.read_csv(ISSUES_FILE)

critical_fk = issues[
    (issues["severity"].str.upper() == "CRITICAL")
    & (issues["rule"] == "INVALID_FOREIGN_KEY")
    & (issues["row_index"] >= 0)
].copy()

QUARANTINE.mkdir(parents=True, exist_ok=True)

for source, group in critical_fk.groupby("source"):

    corrected_file = CORRECTED / f"{source}.csv"

    if not corrected_file.exists():
        print(f"SKIPPED: {source} - corrected file not found")
        continue

    df = pd.read_csv(corrected_file)

    row_indexes = sorted(
        set(group["row_index"].astype(int).tolist())
    )

    valid_indexes = [
        i for i in row_indexes
        if 0 <= i < len(df)
    ]

    rejected = df.iloc[valid_indexes].copy()
    remaining = df.drop(df.index[valid_indexes]).copy()

    quarantine_file = (
        QUARANTINE / f"{source}_cascade_rejected.csv"
    )

    rejected.to_csv(quarantine_file, index=False)
    remaining.to_csv(corrected_file, index=False)

    print(
        f"{source}: before={len(df)}, "
        f"quarantined={len(rejected)}, "
        f"remaining={len(remaining)}"
    )

print("\nCascade quarantine completed.")
print("Corrected source files updated.")
print("Original raw files remain untouched.")