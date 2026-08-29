import json
from r3a.generation import generate_roi

if __name__ == "__main__":
    print(json.dumps(generate_roi(), indent=2))

