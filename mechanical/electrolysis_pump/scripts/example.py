"""Run from scripts/ with python example.py."""
from pathlib import Path

from chip import export_chip


def main():
    output = Path(__file__).resolve().parents[1] / 'output'
    examples = (
        #('example_thumb_spiral', 'thumb', 'spiral', False, False, True),
        #('example_index_spiral', 'index', 'spiral', False, False, False),
        #('example_thumb_serpentine', 'thumb', 'serpentine', False, False, False),
        #('example_index_serpentine', 'index', 'serpentine', False, False, False),
        #('example_inverse_thumb_spiral', 'thumb', 'serpentine', True, False, False),
        #('example_inverse_index_spiral', 'index', 'serpentine', True, False, False),
        #('example_detachable_index_spiral', 'index', 'spiral', False, True, False),
        #('example_flat4', 'flat', 'serpentine', False, False, False),
        #('example_flat3', 'flat', 'serpentine', False, False, False),
        #('example_flat2', 'flat', 'serpentine', False, False, False),
        #('example_flat1', 'flat', 'serpentine', False, False, False),
        #('reverse_spiral', 'index', 'spiral', True, False, True),
        ('reverse_serpentine', 'index', 'serpentine', True, False, True),
    )
    overrides = {
        'example_thumb_spiral': {'electrode_x_offsets': (-2.95, 0.0)},
        'example_index_spiral': {'channel_layout_inset': 0.35, 'channel_w': 1.35, 'electrode_x_offsets': (-2.95, 0.0)},
        'reverse_spiral': {'channel_layout_inset': 0.25, 'channel_w': 1.4,
                           'electrode_x_offsets': (-2, 1), 'block_angle': 30},
        'reverse_serpentine': {'channel_layout_inset': 0.25, 'channel_w': 1.75,
                               'electrode_x_offsets': (-2, 1), 'block_angle': 30, 'hole': 'bottom'},
        'example_flat0': {'channel_w': 1.81, 'electrode_x_offsets': (-2.95, 0.0)},
        'example_flat1': {'channel_w': 1.81, 'electrode_x_offsets': (-2.95, 1)},
        'example_flat2': {'channel_w': 1.81, 'electrode_x_offsets': (-2.95, 2)},
        'example_flat3': {'channel_w': 1.81, 'electrode_x_offsets': (-2.95, 3)},
        'example_flat4': {'channel_w': 1.81, 'electrode_x_offsets': (-2.95, 4)},
    }
    for name, shape, channel, inverse, detachable, block in examples:
        export_chip(
            output / f'{name}.step',
            shape=shape,
            channel_shape=channel,
            inverse=inverse,
            detachable=detachable,
            baffle=True,
            electrode_block=block,
            **overrides.get(name, {}),
        )


if __name__ == '__main__':
    main()
