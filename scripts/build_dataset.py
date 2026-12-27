"""Build the chase-state dataset from raw Cricsheet JSON. Run from the project root."""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from chase_state import chase_states, exclusion_reason  # noqa: E402

RAW_DIR = Path("data/raw/psl_json")
OUT_DIR = Path("data/processed")


def validate(df: pd.DataFrame) -> None:
    """Fail loudly if the data breaks a rule we know must hold."""
    assert df["runs_needed"].gt(0).all(), "a row exists after the target was reached"
    assert df["balls_remaining"].between(1, 120).all(), "balls_remaining out of range"
    assert df["wickets_in_hand"].between(1, 10).all(), "wickets_in_hand out of range"
    assert df["chase_won"].isin([0, 1]).all(), "label must be 0 or 1"
    assert df.groupby("match_id")["chase_won"].nunique().eq(1).all(), "label changes within a match"


def main() -> None:
    files = sorted(RAW_DIR.glob("*.json"))
    rows, excluded = [], []
    for f in files:
        match = json.loads(f.read_text(encoding="utf-8"))
        reason = exclusion_reason(match)
        if reason:
            excluded.append({"match_id": f.stem, "date": match["info"]["dates"][0], "reason": reason})
            continue
        rows.extend(chase_states(match, f.stem))

    df = pd.DataFrame(rows)
    validate(df)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_DIR / "chase_states.csv", index=False)
    excluded_df = pd.DataFrame(excluded, columns=["match_id", "date", "reason"])
    excluded_df.to_csv(OUT_DIR / "excluded_matches.csv", index=False)

    print(f"{len(files)} matches read | {len(excluded_df)} excluded | {df['match_id'].nunique()} chases kept")
    print(f"{len(df):,} chase-state rows -> {OUT_DIR / 'chase_states.csv'}\n")
    print("Excluded by reason:")
    print(excluded_df["reason"].value_counts().to_string(), "\n")
    print("Chases per season and how often the chasing team won:")
    per_match = df.drop_duplicates("match_id")
    print(per_match.groupby("season")["chase_won"].agg(chases="count", chase_win_rate="mean").round(2).to_string())


if __name__ == "__main__":
    main()