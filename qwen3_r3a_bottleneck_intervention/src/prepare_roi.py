import json
from r3a.roi import render_candidates

if __name__ == "__main__":
    print(json.dumps(render_candidates(), indent=2))

