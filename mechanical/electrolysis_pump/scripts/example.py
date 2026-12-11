"""Run from scripts/ with python example.py."""
from pathlib import Path

from chip import export_chip


def main():
    output = Path(__file__).resolve().parents[1] / 'output'
    export_chip(
        output / 'example_thumb_spiral.step',
        shape='thumb',
        channel_shape='spiral',
        inverse=False,
        detachable=False,
        baffle=True,
    )
    export_chip(
            output / 'example_index_spiral.step',
            shape='index',
            channel_shape='spiral',
            inverse=False,
            detachable=False,
            baffle=True,
        )
    export_chip(
            output / 'example_thumb_serpentine.step',
            shape='thumb',
            channel_shape='serpentine',
            inverse=False,
            detachable=False,
            baffle=True,
        )
    export_chip(
                output / 'example_index_serpentine.step',
                shape='index',
                channel_shape='serpentine',
                inverse=False,
                detachable=False,
                baffle=True,
            )
    export_chip(
                output / 'example_inverse_thumb_spiral.step',
                shape='thumb',
                channel_shape='serpentine',
                inverse=True,
                detachable=False,
                baffle=True,
            )
    export_chip(
                output / 'example_inverse_index_spiral.step',
                shape='index',
                channel_shape='serpentine',
                inverse=True,
                detachable=False,
                baffle=True,
            )
    export_chip(
                output / 'example_detachable_index_spiral.step',
                shape='index',
                channel_shape='spiral',
                inverse=False,
                detachable=True,
                baffle=True,
            )


if __name__ == '__main__':
    main()
