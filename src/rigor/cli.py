"""Command-line entrypoint."""
import argparse
import csv
import json
from pathlib import Path
from .workspace import Workspace
from .ingest import ingest, digest_file
from .validate import profile_csv
from .contracts import validate_contract
from .excel import profile_xlsx
from .backup import backup_database
from .audit import summary, write_report
from .watch import scan, watch
from contextlib import closing

def main(argv=None):
    parser = argparse.ArgumentParser(prog="rigor")
    parser.add_argument("--root", type=Path, default=Path("rigor-workspace"))
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("init", "status", "backup", "report", "verify"):
        sub.add_parser(name)
    p = sub.add_parser("ingest"); p.add_argument("file", type=Path); p.add_argument("--delimiter", default=",")
    p = sub.add_parser("profile"); p.add_argument("file", type=Path); p.add_argument("--delimiter", default=",")
    p = sub.add_parser("watch"); p.add_argument("--once", action="store_true"); p.add_argument("--interval", type=float, default=5); p.add_argument("--delimiter", default=",")
    p = sub.add_parser("check"); p.add_argument("file", type=Path); p.add_argument("contract", type=Path); p.add_argument("--delimiter", default=",")
    p = sub.add_parser("profile-excel"); p.add_argument("file", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "check":
            result = validate_contract(args.file, args.contract, args.delimiter)
            print(json.dumps(result, indent=2))
            return 0 if result["passed"] else 1
        elif args.command == "profile-excel":
            result = profile_xlsx(args.file)
        elif args.command == "profile":
            result = profile_csv(args.file, args.delimiter)
        else:
            ws = Workspace(args.root).initialize()
            if args.command == "init": result = {"workspace": str(ws.root)}
            elif args.command == "ingest": result = ingest(ws, args.file, args.delimiter)
            elif args.command == "status": result = summary(ws)
            elif args.command == "backup": result = {"backup": str(backup_database(ws))}
            elif args.command == "report": result = {"report": str(write_report(ws))}
            elif args.command == "verify":
                with closing(ws.connect()) as con:
                    digests = [r[0] for r in con.execute("SELECT digest FROM artifacts")]
                failed = []
                for digest in digests:
                    path = ws.archive / digest
                    if path.is_symlink() or not path.is_file() or digest_file(path) != digest:
                        failed.append(digest)
                result = {"checked": len(digests), "failed": failed}
                print(json.dumps(result, indent=2))
                return int(bool(failed))
            elif args.command == "watch":
                if args.once:
                    _, result = scan(ws, delimiter=args.delimiter)
                else:
                    for results in watch(ws, args.interval, args.delimiter):
                        if results: print(json.dumps(results), flush=True)
                    return 0
        print(json.dumps(result, indent=2))
        return int(isinstance(result, list) and any(x.get("status") == "error" for x in result))
    except (OSError, ValueError, UnicodeError, csv.Error) as exc:
        parser.exit(1, f"rigor: {exc}\n")
    except KeyboardInterrupt:
        return 0

if __name__ == "__main__":
    raise SystemExit(main())
