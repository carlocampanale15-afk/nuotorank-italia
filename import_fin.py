import json
from pathlib import Path
from datetime import datetime, timezone

DATA_DIR = Path("data")
RANKINGS_FILE = DATA_DIR / "rankings.json"

def main():
    DATA_DIR.mkdir(exist_ok=True)

    database = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "results": []
    }

    if RANKINGS_FILE.exists():
        old = json.loads(RANKINGS_FILE.read_text(encoding="utf-8"))
        database["results"] = old.get("results", [])

    RANKINGS_FILE.write_text(
        json.dumps(database, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("Database NuotoRank Italia aggiornato.")
    print("Risultati importati:", len(database["results"]))
    print("Nessun tempo inventato o aggiunto.")

if __name__ == "__main__":
    main()
