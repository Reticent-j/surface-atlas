"""Command-line entry points. Run python -m sceneset --help."""

import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(prog="python -m sceneset")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in [
        ("fetch", "Fetch and checksum the two source archives"),
        ("atlas", "Build the SQL catalog and duplicate audit"),
        ("vision", "Train and evaluate the patch classifier"),
        ("experiment", "Replay paired optical blur interventions"),
        ("review", "Build budget curves, charts, and dashboard data"),
        ("all", "Fetch sources and rebuild the four projects in order"),
    ]:
        commands.add_parser(name, help=help_text)
    score = commands.add_parser("score", help="Score one new component view")
    score.add_argument("image", type=Path)
    audit = commands.add_parser(
        "estimate", help="Estimate marked-view share from labeled audit queues"
    )
    audit.add_argument(
        "manifest", type=Path, help="JSON array of labeled queue outputs"
    )
    queue = commands.add_parser(
        "queue", help="Select ranked views plus one random audit from one component"
    )
    queue.add_argument("images", type=Path, nargs="+")
    queue.add_argument("--budget", type=int, required=True)
    queue.add_argument(
        "--seed",
        type=int,
        required=True,
        help="Independent random seed for this component",
    )
    args = parser.parse_args()
    if args.command == "estimate":
        from .review.policy import estimate

        print(json.dumps(estimate(json.loads(args.manifest.read_text())), indent=2))
        return
    if args.command in {"score", "queue"}:
        from .vision import score_image

        if args.command == "score":
            result = score_image(args.image)
        else:
            from .review.policy import select_audit

            paths = sorted(p.resolve() for p in args.images)
            if args.budget < 1 or len(set(paths)) != len(paths):
                parser.error("Use distinct images and a positive review budget")
            rows = [
                {"image": str(p), "position": i, "score": score_image(p)["rank_score"]}
                for i, p in enumerate(paths)
            ]
            result = {
                "eligible_views": len(rows),
                "selected": select_audit(rows, args.budget, args.seed),
            }
        print(json.dumps(result, indent=2))
        return
    from . import atlas, vision, experiment, review

    stages = {
        "fetch": atlas.fetch,
        "atlas": atlas.run,
        "vision": vision.run,
        "experiment": experiment.run,
        "review": review.run,
    }
    if args.command == "all":
        for stage in stages.values():
            stage()
    else:
        stages[args.command]()


if __name__ == "__main__":
    main()
