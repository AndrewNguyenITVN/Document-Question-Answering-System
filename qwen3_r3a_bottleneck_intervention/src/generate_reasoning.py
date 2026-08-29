import json
from r3a.generation import generate_reasoning

if __name__ == "__main__":
    print(json.dumps(generate_reasoning(), indent=2))

