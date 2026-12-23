# Electrolysis Pump — Electrolyte Retention Tests

## 1. Objective

Evaluate whether cotton and polyvinyl alcohol (PVA) cryogel can retain the electrolyte inside the smart nail's electrolysis chamber, maintain electrode wetting in different orientations, and allow the generated gas to exit into the fluid delivery system without carrying liquid electrolyte with it.

## 2. Experimental Setup

### Bulk chamber

Three configurations were tested in a 30 × 30 × 30 mm cubic chamber using a 20% NaCl solution:

- Free liquid electrolyte
- Cotton saturated with electrolyte
- 5% PVA cryogel, prepared with three freeze–thaw cycles

The PVA was measured immediately after injection and again after a two-hour bath in the electrolyte solution.

<img src="media/bulk-material-tests.webp" width="420" alt="Cubic test chambers containing porous materials and wire electrodes">

*Bulk test chambers used to evaluate electrolyte retention and electrical resistance.*

### Integrated microfluidic chip

The electrolysis chamber is integrated into a 3.3 mm-thick nail body. The design includes:

| Parameter | Specification |
| --- | --- |
| Wall thickness | 0.4 mm |
| Electrode hole diameter | 0.85 mm |
| Electrode spacing (center-to-center) | 3 mm |
| Electrode mounting block angle | 30° |
| Chamber features | Internal baffles |
| Spiral channel width | 1.4 mm |
| Serpentine channel width | 1.75 mm |
| Liquid storage volume | ~350 µL |

Electrolysis generates gas inside the chamber, producing pressure to drive the stored liquid through the spiral or serpentine delivery channel. Cotton and PVA are placed only inside the electrolysis chamber, not in the delivery channel.

<img src="media/cotton-filled-chip.webp" width="300" alt="Transparent serpentine chip with cotton inside the electrolysis chamber">

*Updated serpentine chip with cotton inside the electrolysis chamber.*

## 3. Results

### Electrical resistance

| Material | Bulk chamber | Integrated chip |
| --- | ---: | ---: |
| Free solution | 50–300 kΩ (variable) | ~200 kΩ |
| Cotton | ~200 kΩ (stable) | ~200 kΩ |
| PVA cryogel | ~2 MΩ initially; ~300 kΩ after 2 h bath | ~200 kΩ |

The free solution showed variable resistance in the cubic chamber but more stable measurements in the microfluidic chamber. Cotton provided stable resistance in the bulk chamber. PVA resistance decreased by approximately 85% after soaking.

### Pumping performance

A chip with an approximately 350 µL storage chamber emptied in approximately 7 minutes, corresponding to an average liquid delivery rate of **~50 µL/min**. This is an estimate from the stored volume and emptying time, not a direct gas-flow measurement.

### Electrolyte displacement without retention material

<img src="media/bubble-formation.gif" width="440" alt="Gas bubble growing inside the electrolysis chamber without cotton">

*Five-second time-lapse (5× speed) of gas accumulation and liquid displacement before adding cotton.*

In the unfilled electrolysis chamber, generated gas accumulated in an unintended region and displaced liquid electrolyte into the delivery path instead of consistently sending gas into it. The GIF shows gas collecting in the chamber while dyed liquid is discharged from the chip.

## 4. Discussion

- **Electrolyte retention:** Both cotton and PVA improved qualitative pumping performance by retaining liquid electrolyte inside the electrolysis chamber across the orientations tested. Instead of losing electrolyte into the delivery path, the chamber released generated gas while keeping the electrodes in contact with liquid. This addresses the orientation-dependent liquid displacement and electrode dewetting problem. Quantitative comparisons of pumping efficiency between materials have not yet been established.
- **Cotton reproducibility:** Cotton is easy to integrate and provides stable resistance, but the amount and packing density are difficult to reproduce consistently between devices. A standardized pre-cut insert or controlled dry mass could improve repeatability.
- **PVA shrinkage:** PVA can be formed directly inside the chamber, but shrinkage was observed. This may create gaps around the gel and compromise electrode contact or electrolyte retention over time.
- **Electrical characterization:** The similar resistance readings in the integrated chip do not establish equivalent electrolysis performance. Resistance readings from a multimeter cannot be assumed to remain constant under operating voltage. Current–voltage (I–V) and effective resistance–voltage (R = V/I) curves are still needed, along with operating current over time, to relate electrical behavior to pumping flow.
- **Electrode design and fabrication:** An open question is whether alternative electrode geometries could improve liquid delivery within the limited nail thickness. Electrode surface area, wetting and bubble release should be considered when comparing wire, thin planar or mesh electrodes. Potential fabrication approaches for a compatible, safer electrolyte system include cut metal foil, commercially available mesh and patterned thin films. These concepts remain untested.

<img src="media/pva-shrinkage.webp" width="350" alt="PVA gel contracted away from the walls of the cubic chamber">

*Observed PVA shrinkage, leaving visible gaps between the gel and chamber walls.*

> **Safety note:** These are bench-test observations, not validation for wearable use. Aqueous NaCl electrolysis can generate chlorine and other reactive chlorine species as well as hydrogen; the generated gas should not be assumed to be air or hydrogen alone. A safer electrolyte and gas/pressure safety assessment are needed before further powered optimization or use on a person or animal. See [OpenStax: Electrolysis](https://openstax.org/books/chemistry/pages/17-7-electrolysis).
