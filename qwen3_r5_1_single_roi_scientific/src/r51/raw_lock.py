from .config import *
from .io_utils import git, read_json, read_jsonl, sha256_file, write_json
from .preflight import now

def create_raw_lock():
    cfg=read_json(PREREG); rows=read_jsonl(RAW); resource=read_json(OUTPUTS/"r5_1_resource_telemetry.json")
    if len(rows)!=150 or resource["qwen_calls_total"]!=150 or any(r["qwen_calls"]!=1 for r in rows): raise RuntimeError("Arm-A raw lifecycle incomplete")
    lock={"schema_version":1,"created_utc":now(),"status":"R5_1_SINGLE_ROI_RAW_LOCKED_BEFORE_EVALUATOR","rows":150,"qwen_model_loads":resource["qwen_model_loads"],"qwen_calls":resource["qwen_calls_total"],"evaluator_calls":0,"population_sha256":cfg["population"]["artifact_sha256"],"C3_input_sha256":cfg["baseline"]["raw_artifact_sha256"],"ROI_selected_sha256":cfg["ROI_policy"]["selected_artifact_sha256"],"preregistered_config_sha256":sha256_file(PREREG),"raw_predictions_sha256":sha256_file(RAW),"resource_telemetry_sha256":sha256_file(OUTPUTS/"r5_1_resource_telemetry.json"),"failure_count":resource["failures"],"raw_rows_identity_sha256":__import__('hashlib').sha256(''.join(r["sample_id"]+r["raw_prediction"] for r in rows).encode()).hexdigest(),"evaluator_forbidden_until_this_lock_committed":True}
    write_json(RAW_LOCK,lock); return lock
