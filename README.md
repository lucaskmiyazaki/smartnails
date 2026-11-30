# Nail

## Structure

```
mechanical/
  scripts/   Python (CadQuery) scripts that generate the 3D models
  output/    Generated models (STL/STEP) — git-ignored, regenerate locally
electronics/ Schematics, PCB, BOM
firmware/    Microcontroller code
```

## Generating 3D models

Requires [CadQuery](https://cadquery.readthedocs.io/):

```
pip install cadquery
python mechanical/scripts/spiral_chip.py
```

Outputs are written to `mechanical/output/` regardless of the current working directory.
