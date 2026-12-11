import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.faq_suggestion_service import seed_collection, suggest


def main() -> None:
    if not os.environ.get("INFRAI_API_KEY"):
        raise SystemExit("Set INFRAI_API_KEY before running the demo.")
    seed_collection()
    for entry in suggest("Where can I find my order receipt?"):
        print(f"[{entry.area}] {entry.question}\n  {entry.answer}")


if __name__ == "__main__":
    main()
