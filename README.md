# Particle Tracking and Interfacial Recovery Rheology

Two Python workflows for connecting microscopy-based particle motion to
interfacial strain and recovery rheology:

1. **Particle tracking and strain** — detect and link particles with
   [Trackpy](https://soft-matter.github.io/trackpy/), convert drift-corrected
   displacement from pixels to micrometers, calculate strain, and export
   time-series data.
2. **Recovery rheology** — split measured strain into recoverable and
   unrecoverable components, combine it with rheometer time-sweep data, and
   calculate interfacial storage and loss moduli.
<img width="326" height="414.5" alt="image" src="https://github.com/user-attachments/assets/844fdeee-4757-4114-a6d3-623dc1d748ab" />

The workflows are separate so each can be used or adapted independently.

## Workflows

This project contains two complementary workflows: one converts microscopy
images into particle trajectories and strain data; the other analyzes
interfacial recovery rheology.

### 1. Particle tracking and strain

Detect particles, link them into trajectories, correct for drift, and convert
displacement from pixels to micrometers and strain.

<table>
  <tr>
    <td align="center"><img src="assets/microscopy_particles.png" width="300" alt="Microscopy image of particles"><br><sub>Microscopy image</sub></td>
    <td align="center"><img src="assets/particle_detections.png" width="300" alt="Detected particles"><br><sub>Particle detections</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="assets/particle_trajectories.png" width="300" alt="Tracked particle trajectories"><br><sub>Particle trajectories</sub></td>
    <td align="center"><img src="assets/particle_displacement.png" width="300" alt="Particle displacement over time"><br><sub>Displacement over time</sub></td>
  </tr>
</table>

### 2. Interfacial recovery rheology

Use strain-recovery data and rheometer time-sweep measurements to estimate
recoverable and unrecoverable contributions, then calculate interfacial
storage and loss moduli.

<table>
  <tr>
    <td align="center"><img src="assets/interfacial_recovery_schematic.png" width="420" alt="Schematic of interfacial recovery rheology"><br><sub>Strain-decomposition schematic</sub></td>
    <td align="center"><img src="assets/moduli_strain_sweep.png" width="420" alt="Interfacial moduli versus strain"><br><sub>Example modulus-versus-strain plot</sub></td>
  </tr>
</table>

The workflows are provided separately so you can run or adapt each one
independently. Example figures are illustrative; validate the calibration and
analysis settings against your own experiment.

## Files

- [`particle_tracking_strain.ipynb`](particle_tracking_strain.ipynb) — image
  loading, feature detection, trajectory linking, drift correction, pixel-to-µm
  conversion, strain calculation, and spreadsheet export.
- [`interfacial_recovery_rheology.ipynb`](interfacial_recovery_rheology.ipynb)
  — notebook walkthrough for the recovery-analysis script.
- [`Interfacial_recovery_rheology.py`](Interfacial_recovery_rheology.py) —
  reusable command-line implementation of the recovery calculations.
- [`iterations_template.csv`](iterations_template.csv) — required CSV column
  headers for associating each recovery iteration with workbook data.

## Getting started

Use Python 3.10 or later. Install the packages used by the workflows:

```bash
python -m pip install numpy pandas matplotlib openpyxl pims trackpy
```

For notebook use, also install Jupyter:

```bash
python -m pip install jupyter
jupyter lab
```

### 1. Track particles and calculate strain

Open `particle_tracking_strain.ipynb` and update its image-sequence path to
match your files. Adjust the Trackpy feature diameter, `minmass`, link search
range, and stub filter for your images. Set the calibration values to match
your experiment before interpreting the output:

- `mpp`: micrometers per pixel
- `fps`: camera frames per second
- `r_ring_um`: ring radius in micrometers
- `strain_constant`: instrument geometry strain constant
- displacement axis: choose the axis aligned with the rotational arc

The notebook exports a spreadsheet with `Time (s)` and `Strain (%)` columns,
which can be used as recovery data in the next workflow. Raw microscopy image
sequences are not included.

### 2. Calculate recovery rheology

The recovery workflow expects:

- A merged Excel workbook containing strain-versus-time sheets and a
  `Timesweepdata` sheet.
- An iterations CSV with the columns shown in `iterations_template.csv`:
  `level`, `iteration_in_level`, `sheet`, `applied_strain_pct`, `t_n`, and
  `phase_rad`.

Run the command-line script from the project directory:

```bash
python Interfacial_recovery_rheology.py path/to/merged_workbook.xlsm \
  --iterations path/to/iterations.csv \
  --out recovery_results.xlsx
```

The script writes an Excel workbook containing iteration-level calculations,
strain-level moduli, and averaged time-sweep data, plus a moduli-versus-strain
plot. The default angular frequency is `1 rad/s` and the phase lag is
`13 degrees`; pass `--omega` or `--delta-deg` to match your experiment.
`--use-measured-phase` uses the time-sweep phase angle instead of the fixed
phase lag. See the notebook and script docstrings for calculation details.

**Data note:** Experimental workbooks and raw microscopy sequences are not
included. The example figures illustrate the workflow and are not a substitute
for validating the calibration and analysis parameters against your own data.

## Reference

B. K. C., J. J. Griebler, S. Rogers, and G. F. Christopher, “Understanding
soft glassy rheology and yielding of particle laden interfaces through strain
decomposition,” *Journal of Colloid and Interface Science*, vol. 724 (2026),
article 141262. [https://doi.org/10.1016/j.jcis.2026.141262](https://doi.org/10.1016/j.jcis.2026.141262)

The related paper's first page is included as a preview; the full PDF is not
included in this repository.
