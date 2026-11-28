import argparse
import json

from . import atlas, vision, experiment

parser = argparse.ArgumentParser(prog="python -m sceneset")
commands = parser.add_subparsers(dest="command", required=True)
stages = {"fetch": atlas.fetch, "atlas": atlas.run, "vision": vision.run, "experiment": experiment.run}
for name in stages:
    commands.add_parser(name)
scorer = commands.add_parser("score")
scorer.add_argument("image")
args = parser.parse_args()
if args.command == "score":
    print(json.dumps(vision.score_image(args.image), indent=2))
else:
    stages[args.command]()
