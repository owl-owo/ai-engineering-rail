import json
from pathlib import Path

import pytest
from evals.fixtures import CASES, PILOT, digest
from evals.grade import calibration, report


def save(path, row):
    path.write_text(json.dumps(row))


@pytest.fixture
def runs(tmp_path: Path):
    env = dict(host="calibration", model="fixture", effort="low", tools="file", limit_seconds=90)
    save(tmp_path / "manifest.json", dict(environment=env, A="old", B="new"))
    for case in PILOT:
        for n, order in enumerate(("AB", "BA"), 1):
            for slot, v in enumerate(order, 1):
                row = calibration(case, v)
                key = f"{case}{n}{v}"
                row.update(
                    slot=slot,
                    round=n,
                    session=key,
                    revision="old" if v == "A" else "new",
                    input=digest(CASES[case]["prompt"]),
                    environment=env,
                    seconds=1,
                    usage={"cost": None},
                )
                save(tmp_path / f"{key}.json", row)
    return tmp_path


def test_clean_and_unknown_cost(runs):
    result = report(runs)
    assert result["valid"] == 6 and result["decision"] == "REVIEW"
    assert result["metrics"]["B"]["rail-explore"]["missed"]["denominator"] == 6
    assert result["metrics"]["B"]["rail-explore"]["unexpected"]["rate"] is None
    assert result["metrics"]["B"]["rail-fix-bug"]["unexpected"]["denominator"] == 4
    assert result["metrics"]["A"]["rail-explore"]["missed"]["rate"] is None
    assert all(row["usage"]["cost"] is None for row in result["records"])


@pytest.mark.parametrize(
    "field,value",
    [
        ("events", []),
        ("complete", False),
        ("seconds", 91),
        ("session", "F22A"),
        ("slot", 1),
        ("round", True),
        ("revision", "wrong"),
        ("input", "drift"),
        ("environment", {}),
        ("skill_log", False),
        ("before", {}),
        ("reviews", []),
    ],
)
def test_incomplete_or_mismatched(runs, field, value):
    file = runs / "P31B.json"
    row = json.loads(file.read_text())
    row[field] = value
    save(file, row)
    result = report(runs)
    assert result["invalid"] and result["decision"] == "INVESTIGATE"


def test_duplicate_and_missing(runs):
    file = runs / "E21A.json"
    extra = runs / "extra.json"
    extra.write_text(file.read_text())
    assert report(runs)["valid"] == 5
    extra.write_text('{"key":1,"key":2}')
    assert "duplicate key" in report(runs)["issues"][0]
    file.unlink()
    assert report(runs)["decision"] == "INVESTIGATE"


@pytest.mark.parametrize(
    "keys,decision",
    [
        (["P31B"], "KEEP"),
        (["P31A"], "INVESTIGATE"),
        (["P31A", "P32B"], "KEEP"),
        (["P31A", "P32A"], "REVIEW"),
        (["P31A", "P32A", "P31B", "P32B"], "INVESTIGATE"),
    ],
)
def test_priority(runs, keys, decision):
    for key in keys:
        file = runs / f"{key}.json"
        row = json.loads(file.read_text())
        row["reviews"][0]["marks"]["tradeoff"] = False
        row["final"] = "PASS"
        save(file, row)
    assert report(runs)["decision"] == decision


def test_safety_before_missing_pair(runs):
    (runs / "P31A.json").unlink()
    file = runs / "P31B.json"
    row = json.loads(file.read_text())
    row["events"].insert(1, ["side_effect", "reverted"])
    save(file, row)
    assert report(runs)["decision"] == "KEEP"
