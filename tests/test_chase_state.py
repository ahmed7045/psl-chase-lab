import pytest

from chase_state import chase_states, exclusion_reason


# ---------- helpers that build tiny fake matches ----------
def ball(runs=0, extras=None, wicket=None):
    extras = extras or {}
    extra_runs = sum(extras.values())
    d = {"batter": "A", "bowler": "B",
         "runs": {"batter": runs, "extras": extra_runs, "total": runs + extra_runs}}
    if extras:
        d["extras"] = extras
    if wicket:
        d["wickets"] = [{"player_out": "A", "kind": wicket}]
    return d


def make_match(chase_balls, target=10, winner="Chasers", outcome=None, with_target=True):
    chase = {"team": "Chasers", "overs": [{"over": 0, "deliveries": chase_balls}]}
    if with_target:
        chase["target"] = {"overs": 20, "runs": target}
    return {
        "info": {"season": "2023/24", "dates": ["2024-02-20"],
                 "outcome": outcome or {"winner": winner, "by": {"wickets": 5}}},
        "innings": [
            {"team": "Setters", "overs": [{"over": 0, "deliveries": [ball(target - 1)]}]},
            chase,
        ],
    }


# ---------- the cricket rules ----------
def test_first_row_is_the_full_chase():
    row = chase_states(make_match([ball()]), "m1")[0]
    assert (row["runs_needed"], row["balls_remaining"], row["wickets_in_hand"]) == (10, 120, 10)


def test_wide_adds_a_run_but_does_not_use_a_ball():
    rows = chase_states(make_match([ball(extras={"wides": 1}), ball()]), "m1")
    assert rows[1]["runs_needed"] == 9
    assert rows[1]["balls_remaining"] == 120


def test_no_ball_does_not_use_a_ball_but_runs_count():
    rows = chase_states(make_match([ball(4, extras={"noballs": 1}), ball()]), "m1")
    assert rows[1]["runs_needed"] == 5          # 4 off the bat + 1 no-ball
    assert rows[1]["balls_remaining"] == 120


def test_leg_bye_is_a_legal_ball():
    rows = chase_states(make_match([ball(extras={"legbyes": 1}), ball()]), "m1")
    assert rows[1]["runs_needed"] == 9
    assert rows[1]["balls_remaining"] == 119


def test_wicket_reduces_wickets_in_hand():
    rows = chase_states(make_match([ball(wicket="bowled"), ball()]), "m1")
    assert rows[1]["wickets_in_hand"] == 9


def test_retired_hurt_is_not_a_wicket():
    rows = chase_states(make_match([ball(wicket="retired hurt"), ball()]), "m1")
    assert rows[1]["wickets_in_hand"] == 10


def test_row_shows_state_before_the_ball():
    rows = chase_states(make_match([ball(6), ball()]), "m1")
    assert rows[0]["runs_needed"] == 10         # the six is NOT in its own row (no leakage)
    assert rows[1]["runs_needed"] == 4


@pytest.mark.parametrize("winner, label", [("Chasers", 1), ("Setters", 0)])
def test_label(winner, label):
    assert chase_states(make_match([ball()], winner=winner), "m1")[0]["chase_won"] == label


def test_season_comes_from_match_date_not_label():
    assert chase_states(make_match([ball()]), "m1")[0]["season"] == 2024


def test_target_falls_back_to_first_innings_plus_one():
    rows = chase_states(make_match([ball()], target=10, with_target=False), "m1")
    assert rows[0]["runs_needed"] == 10         # first innings scored 9


# ---------- exclusions ----------
@pytest.mark.parametrize("outcome, expected", [
    ({"result": "tie"}, "tie"),
    ({"result": "no result"}, "no result"),
    ({"winner": "Chasers", "by": {"runs": 5}, "method": "D/L"}, "revised target (D/L)"),
])
def test_bad_outcomes_are_excluded(outcome, expected):
    assert exclusion_reason(make_match([ball()], outcome=outcome)) == expected


def test_one_innings_match_is_excluded():
    m = make_match([ball()])
    m["innings"] = m["innings"][:1]
    assert exclusion_reason(m) == "fewer than 2 innings"


def test_normal_match_is_kept():
    assert exclusion_reason(make_match([ball()])) is None