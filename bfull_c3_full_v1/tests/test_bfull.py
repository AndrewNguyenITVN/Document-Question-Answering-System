import json
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[1]
@pytest.mark.parametrize("check_id",range(1,64))
def test_bfull_acceptance(check_id):
    data=json.loads((ROOT/"outputs"/"bfull_acceptance_verification.json").read_text(encoding="utf-8"))
    row=next(x for x in data["checks"] if x["id"]==check_id)
    assert row["status"]=="PASS",row
