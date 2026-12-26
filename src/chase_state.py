"""Turn one Cricsheet match (a dict) into chase-state rows."""
from __future__ import annotations

BALLS_PER_INNINGS = 120
NOT_DISMISSALS = {"retired hurt", "retired not out"}


def main_innings(match: dict) -> list[dict]:
    """The two regular innings, ignoring any super overs."""
    return [inn for inn in match.get("innings", []) if not inn.get("super_over")]


def exclusion_reason(match: dict) -> str | None:
    """Why this match can't be used, or None if it's a clean chase."""
    outcome = match["info"].get("outcome", {})
    innings = main_innings(match)
    if len(innings) < 2:
        return "fewer than 2 innings"
    if "result" in outcome:
        return outcome["result"]                    # "tie" or "no result"
    if "method" in outcome:
        return f"revised target ({outcome['method']})"
    if innings[1].get("target", {}).get("overs", 20) != 20:
        return "shortened match"
    return None


def first_innings_total(match: dict) -> int:
    first = main_innings(match)[0]
    return sum(d["runs"]["total"] for over in first["overs"] for d in over["deliveries"])


def chase_states(match: dict, match_id: str) -> list[dict]:
    """One row per delivery of the chase, describing the state BEFORE that ball."""
    info = match["info"]
    chase = main_innings(match)[1]
    target = chase.get("target", {}).get("runs") or first_innings_total(match) + 1
    chase_won = int(info["outcome"].get("winner") == chase["team"])

    runs_scored, legal_balls, wickets = 0, 0, 0
    rows = []
    for over in chase["overs"]:
        for d in over["deliveries"]:
            balls_remaining = BALLS_PER_INNINGS - legal_balls
            runs_needed = target - runs_scored
            rows.append({
                "match_id": match_id,
                "season": int(info["dates"][0][:4]),    # year of match date (raw labels are inconsistent)
                "date": info["dates"][0],
                "batting_team": chase["team"],
                "over": over["over"],
                "runs_needed": runs_needed,
                "balls_remaining": balls_remaining,
                "wickets_in_hand": 10 - wickets,
                "required_run_rate": round(runs_needed * 6 / balls_remaining, 3) if balls_remaining > 0 else None,
                "chase_won": chase_won,
            })

            # Update the state AFTER saving the row, so each row only knows the past.
            extras = d.get("extras", {})
            runs_scored += d["runs"]["total"]               # total already includes extras
            if "wides" not in extras and "noballs" not in extras:
                legal_balls += 1                            # only legal balls use up the 120
            wickets += sum(1 for w in d.get("wickets", []) if w["kind"] not in NOT_DISMISSALS)
    return rows