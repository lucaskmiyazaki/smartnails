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

### PVA cryogel preparation (microfluidic chip)

1. Prepare a 5% aqueous PVA solution by heating and stirring until homogeneous.
2. Inject the solution into the chip's electrolysis chamber only. Keep the fluid-delivery channel free of PVA.
3. Place the filled chips in the 3D-printed freezer rack and carry out three freeze–thaw cycles to form the cryogel in situ.
4. Inject the 20% NaCl electrolyte solution into the electrolysis chamber to hydrate the cryogel. Do not immerse the chip.
5. Inspect the gel for shrinkage and measure its electrical resistance.

<img src="media/pva-preparation-cad.png" width="960" alt="CAD-derived workflow showing PVA injection into the chip, chips in the freezer rack, and electrolyte injection into the chamber">

*Preparation workflow illustrated with the actual eight-slot freezer-rack STL and an earlier serpentine chip CAD model. The syringes and gel are schematic; the chip geometry is illustrative rather than the latest revision.*

The exact freezing/thawing durations, initial salt content of the PVA solution and chip-specific conditioning duration have not been confirmed.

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

### Theoretical gas flow vs. experimental liquid flow

The theoretical calculation assumes that the measured 200 kΩ resistance is constant at the applied voltage of 3 V, the gas is at 25°C and 1 atm, and the Faradaic efficiency for hydrogen production is 100%. These assumptions have not been verified experimentally.

**Step 1 — Estimate the operating current using Ohm's law**

$$
I = \frac{V}{R}
= \frac{3}{200\,000}
= 1.50 \times 10^{-5}\ \mathrm{A}
= 15\ \mathrm{\mu A}
$$

**Step 2 — Calculate the hydrogen molar production rate using Faraday's law**

Two electrons are required to produce one hydrogen molecule. Using the Faraday constant $F = 96{,}485\ \mathrm{C/mol}$:

$$
\dot n_{H_2} = \frac{I}{2F}
$$

$$
\dot n_{H_2}
= \frac{1.50 \times 10^{-5}}{2 \times 96{,}485}
= 7.77 \times 10^{-11}\ \mathrm{mol/s}
$$

**Step 3 — Convert the molar rate into a volumetric flow**

Using the ideal gas law, with the gas constant $R_g = 8.314\ \mathrm{J/(mol\cdot K)}$, temperature $T = 298.15\ \mathrm{K}$ and pressure $P = 101{,}325\ \mathrm{Pa}$:

$$
\dot V_{H_2} = \frac{\dot n_{H_2}R_gT}{P}
$$

$$
\dot V_{H_2}
= \frac{7.77 \times 10^{-11} \times 8.314 \times 298.15}{101325}
= 1.90 \times 10^{-12}\ \mathrm{m^3/s}
$$

Since $1\ \mathrm{m^3} = 10^9\ \mathrm{\mu L}$ and $1\ \mathrm{min} = 60\ \mathrm{s}$:

$$
Q_{H_2} = 1.90 \times 10^{-12} \times 10^9 \times 60
\approx 0.114\ \mathrm{\mu L/min}
$$

**Step 4 — Calculate the ideal total gas flow for water electrolysis**

For ideal water splitting, oxygen is generated at half the molar rate of hydrogen.

$$
Q_{O_2} = \frac{Q_{H_2}}{2} \approx 0.057\ \mathrm{\mu L/min}
$$

$$
Q_{\mathrm{total}} = Q_{H_2} + Q_{O_2}
\approx 0.171\ \mathrm{\mu L/min}
$$

This is a reference calculation for ideal water splitting, not a prediction of the actual gas mixture in the 20% NaCl chamber.

**Step 5 — Calculate the experimental average liquid flow**

$$
Q_{\mathrm{exp}} = \frac{V_{\mathrm{storage}}}{t}
= \frac{350\ \mathrm{\mu L}}{7\ \mathrm{min}}
\approx 50\ \mathrm{\mu L/min}
$$

| Flow | Rate (µL/min) |
| --- | ---: |
| Theoretical H₂ | 0.114 |
| Theoretical O₂ (ideal water splitting) | 0.057 |
| Theoretical total (ideal water splitting) | 0.171 |
| Experimental average liquid delivery | ~50 |

The measured liquid delivery was approximately $50/0.171 \approx 292$ times the ideal total gas flow estimated from the resistance reading (and approximately 438 times the H₂-only flow). Under an ideal one-to-one gas-to-liquid displacement assumption, 350 µL would require about 34 hours at the calculated total gas rate, rather than 7 minutes.

The discrepancy indicates that the 200 kΩ multimeter reading cannot yet be used to predict pump operation reliably. The chamber is an electrochemical cell with a potentially nonlinear current–voltage response, and gas production is governed by the actual operating current, not the resistance reading alone. Capillary transport, gravity, pre-existing gas pressure and unintended electrolyte displacement may also affect the measured liquid flow. The comparison is therefore not a measure of gas-generation efficiency; direct operating current and gas-volume measurements are needed to resolve it.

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

