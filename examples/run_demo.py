"""Run an end-to-end demo without touching a user's real files."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from rigor.workspace import Workspace
from rigor.ingest import ingest
from rigor.contracts import validate_contract
from rigor.audit import summary
from rigor.backup import backup_database

def main():
    directory = Path(__file__).parent
    with TemporaryDirectory() as temp:
        ws = Workspace(Path(temp)).initialize()
        file = directory / "sample.csv"
        print(json.dumps(validate_contract(file, directory / "contract.json"), indent=2))
        print(ingest(ws, file)["status"])
        print(ingest(ws, file)["status"])
        print(json.dumps(summary(ws), indent=2))
        print("Snapshot verified:", backup_database(ws).is_file())

if __name__ == "__main__":
    main()
