"""Run from scripts/ with python -m utils.example."""
from pathlib import Path

import cadquery as cq

from chip import build_chip


def main():
    output = Path(__file__).resolve().parents[2] / 'output'
    output.mkdir(parents=True, exist_ok=True)

    body, _ = build_chip()
    cq.exporters.export(body, str(output / 'example_index.step'))

    body, reservoir = build_chip(
        shape='thumb',
        channel_shape='serpentine',
        inverse=True,
        detachable=True,
        baffle=True,
        channel_w=1.35,
    )
    cq.exporters.export(body, str(output / 'example_thumb_inverse.step'))
    cq.exporters.export(reservoir, str(output / 'example_thumb_inverse_reservoir.step'))


if __name__ == '__main__':
    main()
