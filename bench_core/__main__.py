import argparse
import sys
from pathlib import Path

from .contract import load, prepare, read
from .execution import ingest
from .report import report
from .review import packet, rate


def main():
    parser = argparse.ArgumentParser(prog="bench-core")
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("init", "dry-run", "run", "import", "capture", "blind", "rate", "report"):
        cmd = commands.add_parser(name)
        if name in ("init", "dry-run"):
            cmd.add_argument("pack", type=Path)
            cmd.add_argument("config", type=Path)
        if name != "dry-run":
            cmd.add_argument("root", type=Path)
        if name in ("run", "import", "capture"):
            cmd.add_argument("--trust", action="store_true", required=True,
                             help="allow checks and candidate code to execute with host access")
            cmd.add_argument("setup")
            cmd.add_argument("task")
            cmd.add_argument("attempt", type=int)
        if name == "run":
            cmd.add_argument("--timeout", type=int, default=1800)
            cmd.add_argument("command", nargs=argparse.REMAINDER)
        if name in ("import", "capture", "rate"):
            cmd.add_argument("source", type=Path)
        if name == "capture":
            cmd.add_argument("--metadata", type=Path)
        if name == "report":
            cmd.add_argument("--unblind", action="store_true",
                             help="reveal setup identities before ratings are submitted")
        if name == "blind":
            cmd.add_argument("--sample", type=int)
    args = parser.parse_args()
    try:
        if args.action in ("init", "dry-run"):
            return prepare(args.pack, read(args.config), getattr(args, "root", None))
        root = args.root.resolve()
        plan = load(root)
        if args.action == "report":
            report(root, plan, args.unblind)
        elif args.action == "blind":
            packet(root, plan, args.sample)
        elif args.action == "rate":
            rate(root, args.source)
        else:
            ingest(root, plan, (args.setup, args.task, args.attempt), args)
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
