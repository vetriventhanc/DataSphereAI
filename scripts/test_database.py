import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.database.engine import get_database_info


def main():

    print("=" * 60)
    print("DATASPHERE AI - DATABASE DIAGNOSTICS")
    print("=" * 60)

    information = get_database_info()

    for key, value in information.items():
        print(f"\n{key}: {value}")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()