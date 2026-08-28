import json
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[1]
ACCEPT=ROOT/"outputs"/"pc4_acceptance_verification.json"
@pytest.mark.parametrize("check_id",range(1,66))
def test_pc4_acceptance_check(check_id):
    data=json.loads(ACCEPT.read_text(encoding="utf-8"))
    row=next(x for x in data["checks"] if x["id"]==check_id)
    assert row["status"]=="PASS",row
