"""Prepare the listening order offline. No API, account access, scores or recordings saved."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
WEIGHTS = (25, 25, 15, 15, 10, 5, 5)
PROMPTS = ("time", "rate", "change", "english", "breakfast", "interrupt")


def order(pair):
    return ("rhythm", "baseline") if pair % 2 else ("baseline", "rhythm")


def score(ratings, gates):
    if len(gates) != 4 or any(item is not True for item in gates):
        return None
    if len(ratings) != len(WEIGHTS) or any(type(x) is not int or not 1 <= x <= 5 for x in ratings):
        return None
    return sum(w*x for w,x in zip(WEIGHTS, ratings))/100


def validate_cases():
    rows = json.loads((HERE.parents[2]/"docs/THAI_VOICE_CASES.json").read_text(encoding="utf8"))
    fixtures = json.loads((HERE/"fixtures.json").read_text(encoding="utf8"))
    if not set(PROMPTS) <= fixtures.keys() or len(set(r["id"] for r in rows)) != len(rows):
        raise ValueError("prompt list or duplicate case")
    for row in rows[157:]:
        if (row.get("offline_only") is not True or row["id"] in fixtures or
                not all(row.get(k) for k in ("category","utterance","expected","required","prohibited","criteria"))):
            raise ValueError("case metadata")
    return len(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pair", type=int, default=0)
    args = parser.parse_args()
    print("Plan only. Offline cases checked:",validate_cases())
    print("Direct / Aoede / operator order:",*order(args.pair))
    print("Approved IDs:",*PROMPTS)
