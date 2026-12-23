# Nail

[View the Nail demo video (MP4, 32.3 MiB)](media/nail-demo.mp4)

## Structure

```
mechanical/                One folder per component
  electrolysis_pump/       Spiral-chip pump (README: dimensions, print settings, SOP)
    tests/                 Bench reports and supporting media
    scripts/               Unified CadQuery generator (chip.py) and supporting utils/
    output/                Generated models (STL/STEP), git-ignored
  cr1220_battery_holder/   Bayonet holder for a CR1220 coin cell (coin-cell version)
    scripts/
    output/
electronics/               One folder per hardware version
  shopping_list.csv        BOM / shopping list (parts + PCB-making supplies)
  esp32_lipo/              XIAO ESP32-C3 + 3.7 V LiPo (KiCad + PCB-making SOP)
  an54lv15_coin/           AN54LV15 + 3 V coin cell (KiCad), not started
firmware/                  Microcontroller code
```

See the [electrolyte retention tests](mechanical/electrolysis_pump/tests/electrolyte-retention/README.md) for a comparison of free electrolyte, cotton, and PVA cryogel.

## Generating 3D models

Requires [CadQuery](https://cadquery.readthedocs.io/):

```
pip install cadquery shapely
python -m mechanical.electrolysis_pump.scripts.utils.spiral_chip
python -m mechanical.electrolysis_pump.scripts.utils.serpentine_chip
python mechanical/cr1220_battery_holder/scripts/cr1220_bayonet_reinforced.py
```

Each script writes to its component's `output/` folder, wherever you run it from.
