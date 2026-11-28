import argparse
import json

from . import atlas

parser = argparse.ArgumentParser(prog="python -m sceneset")
commands = parser.add_subparsers(dest="command", required=True)
stages = {"fetch": atlas.fetch, "atlas": atlas.run}
for name in stages:
    commands.add_parser(name)
stages[parser.parse_args().command]()
