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
<img width="652" height="829" alt="image" src="https://github.com/user-attachments/assets/844fdeee-4757-4114-a6d3-623dc1d748ab" />

The workflows are separate so each can be used or adapted independently.

## Example figures

| Particle tracking | Strain decomposition |
|---|---|
| ![Example particle trajectories](assets/particle_trajectories.png) <img width="385" height="384" alt="image" src="https://github.com/user-attachments/assets/cd4b0946-4c2c-4e68-b293-e12eb583bb4d" /> <img width="683" height="700" alt="image" src="https://github.com/user-attachments/assets/4d02748e-54d2-441c-88db-08ea790d36de" /> <img width="470" height="385" alt="image" src="https://github.com/user-attachments/assets/3387f211-cac5-4209-b7c3-9ee6bcac4dbb" />

 | ![Schematic interfacial recovery rheology](assets/interfacial_recovery_schematic.png) | 


More supplied figures are in [`assets/`](assets/), including the microscopy
frame, detections, displacement plot, modulus sweep, and an authorized first
page preview of the related paper.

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
