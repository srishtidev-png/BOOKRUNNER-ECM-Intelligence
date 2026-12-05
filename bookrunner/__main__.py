import argparse
from contextlib import closing

from .engine import Offer, reconcile
from .store import build_database, import_comparables, import_market, values_at


def main():
    parser = argparse.ArgumentParser(description="BOOKRUNNER local research utilities")
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init-db")
    init.add_argument("path")
    check = sub.add_parser("reconcile")
    check.add_argument("--cutoff", default="2024-05-29")
    market = sub.add_parser("import-market")
    market.add_argument("database")
    market.add_argument("csv")
    market.add_argument("--provider", required=True)
    market.add_argument("--license-ref", required=True)
    comps = sub.add_parser("import-comparables")
    comps.add_argument("database")
    comps.add_argument("csv")
    artifacts = sub.add_parser("artifacts")
    artifacts.add_argument("--output", default="deliverables")
    args = parser.parse_args()
    if args.command == "artifacts":
        from .publications import build_outputs
        build_outputs(args.output)
    elif args.command == "init-db":
        with closing(build_database(args.path)) as db:
            print(f"{db.execute('SELECT count(*) FROM issuer').fetchone()[0]} issuers")
    elif args.command == "import-market":
        with closing(build_database(args.database)) as db:
            print(f"Imported {import_market(db, args.csv, args.provider, args.license_ref)} rows")
    elif args.command == "import-comparables":
        with closing(build_database(args.database)) as db:
            print(f"Imported {import_comparables(db, args.csv)} rows")
    else:
        with closing(build_database()) as db:
            facts = values_at(db, args.cutoff)
        if "primary_ads" not in facts:
            parser.error("Full Arm terms unavailable at this cutoff")
        checks = reconcile(Offer.from_facts(facts), facts)
        for label, passed in checks.items():
            print(f"{'PASS' if passed else 'FAIL'}  {label}")
        return 0 if all(checks.values()) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

