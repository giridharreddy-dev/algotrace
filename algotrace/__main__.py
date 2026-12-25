"""Run the web lab, or execute a reproducible trace from the command line."""

import argparse
import json

from . import __version__
from .algorithms import CATALOG, CATEGORIES, compare_sorts, run_algorithm
from .server import make_server


def main():
    parser = argparse.ArgumentParser(description="AlgoTrace — an offline Python algorithm lab")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command")
    serve = sub.add_parser("serve", help="Start the browser lab on 127.0.0.1")
    serve.add_argument("--port", type=int, default=8765)
    listing = sub.add_parser("list", help="List algorithm identifiers and categories")
    listing.add_argument("--category", choices=("all", *(key for key, _ in CATEGORIES)), default="all")
    run = sub.add_parser("run", help="Print a JSON result and trace")
    run.add_argument("algorithm", choices=CATALOG)
    run.add_argument("--values", default="12,7,19,3,15,8,2,11")
    run.add_argument("--target", type=int, help="Search target, two-sum target, window size, or rotation positions")
    run.add_argument("--grid", help="AI grid preset (trap, weighted, maze, open, blocked) or JSON object")
    run.add_argument("--params", help="Optional JSON object with text, pattern, graph, dataset, or params fields")
    run.add_argument("--compare", action="store_true", help="Compare all comparison/distribution sorts on this input")
    args = parser.parse_args()
    if args.command == "list":
        for name, spec in CATALOG.items():
            if args.category in ("all", spec.category):
                print(f"{name:24} {spec.category:16} {spec.title}")
        return
    if args.command == "run":
        try:
            values = [] if not args.values.strip() else [int(part.strip()) for part in args.values.split(",")]
            grid = None
            if args.grid:
                stripped = args.grid.strip()
                grid = json.loads(stripped) if stripped.startswith("{") else stripped
            extra = json.loads(args.params) if args.params else {}
            if not isinstance(extra, dict):
                raise ValueError("--params must decode to a JSON object.")
            result = (
                compare_sorts(values)
                if args.compare
                else run_algorithm(
                    args.algorithm,
                    values,
                    args.target,
                    grid=grid,
                    graph=extra.get("graph"),
                    text=extra.get("text"),
                    pattern=extra.get("pattern"),
                    dataset=extra.get("dataset"),
                    params=extra.get("params"),
                )
            )
        except (ValueError, json.JSONDecodeError) as error:
            parser.error(str(error))
        print(json.dumps(result, indent=2))
        return
    port = getattr(args, "port", 8765)
    if not 0 <= port <= 65535:
        parser.error("Port must be from 0 to 65535.")
    try:
        server = make_server(port)
    except OSError as error:
        parser.exit(1, f"Could not start AlgoTrace: {error}\nTry: python -m algotrace serve --port 8766\n")
    print(f"AlgoTrace is ready: http://127.0.0.1:{server.server_port}", flush=True)
    print("Local only. Stop with Ctrl+C. No external services or accounts needed.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
