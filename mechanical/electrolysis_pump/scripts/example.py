"""Run from scripts/ with python example.py."""
from pathlib import Path

from chip import export_chip


def main():
    output = Path(__file__).resolve().parents[1] / 'output'
    examples = (
        ('example_thumb_spiral', 'thumb', 'spiral', False, False),
        ('example_index_spiral', 'index', 'spiral', False, False),
        ('example_thumb_serpentine', 'thumb', 'serpentine', False, False),
        ('example_index_serpentine', 'index', 'serpentine', False, False),
        ('example_inverse_thumb_spiral', 'thumb', 'serpentine', True, False),
        ('example_inverse_index_spiral', 'index', 'serpentine', True, False),
        ('example_detachable_index_spiral', 'index', 'spiral', False, True),
    )
    for name, shape, channel, inverse, detachable in examples:
        offsets = (-2.95, 0.0) if name == 'example_thumb_spiral' else None
        export_chip(
            output / f'{name}.step',
            shape=shape,
            channel_shape=channel,
            inverse=inverse,
            detachable=detachable,
            baffle=True,
            electrode_block=not inverse,
            electrode_x_offsets=offsets,
        )


if __name__ == '__main__':
    main()
