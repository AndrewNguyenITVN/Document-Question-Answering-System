import json
from r3a.roi import score_and_select

if __name__ == "__main__":
    print(json.dumps(score_and_select(), indent=2))

