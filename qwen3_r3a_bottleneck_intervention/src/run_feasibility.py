import json
from r3a.feasibility import run_feasibility

if __name__ == "__main__":
    print(json.dumps(run_feasibility(), indent=2))

