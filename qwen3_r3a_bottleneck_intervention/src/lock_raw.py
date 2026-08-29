import argparse
import json
from r3a.locks import lock_arm

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("arm", choices=["A", "B", "a", "b"])
    print(json.dumps(lock_arm(parser.parse_args().arm), indent=2))

