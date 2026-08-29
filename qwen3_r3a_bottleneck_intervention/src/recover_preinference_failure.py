import json
from r3a.recovery import recover_preinference_prompt_plumbing_failure

if __name__ == "__main__":
    print(json.dumps(recover_preinference_prompt_plumbing_failure(), indent=2))

