import json
from r3a.recovery import apply_final_arm_b_budget_amendment

if __name__ == "__main__":
    print(json.dumps(apply_final_arm_b_budget_amendment(), indent=2))

