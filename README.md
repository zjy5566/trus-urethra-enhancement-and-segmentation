# TRUS Urethra Enhancement and Segmentation

English | [简体中文](README.zh-CN.md)

[![CI](https://github.com/zjy5566/trus-urethra-enhancement-and-segmentation/actions/workflows/ci.yml/badge.svg)](https://github.com/zjy5566/trus-urethra-enhancement-and-segmentation/actions/workflows/ci.yml)
[![License: MIT (code)](https://img.shields.io/badge/code%20license-MIT-blue.svg)](LICENSE)

A compact 3D image-processing workflow for highlighting tube-like urethral
candidates in transrectal ultrasound (TRUS), inspecting them in multiplanar
views, and selecting candidate voxels for 3D visualization.

This repository shares the **processing approach and visualization tools**. The
output is a normalized feature-response map and a fixed-threshold candidate
mask—not a trained model, a ground-truth urethra annotation, or a clinically
validated segmentation.

<a href="assets/mpr-feature-overlay.png">
  <img src="assets/mpr-feature-overlay.png" alt="Interactive axial, coronal, sagittal, and oblique TRUS views with a multi-scale Hessian feature-response overlay" width="100%">
</a>

*The interactive MPR viewer after feature extraction. The colour overlay shows
the continuous multi-scale Hessian response on the axial, coronal, sagittal,
and oblique views. Click the image for the full-resolution screenshot.*

## The idea

The urethra can be difficult to distinguish from speckle and surrounding tissue
in TRUS. Instead of training a network, this project looks for local 3D
curvature patterns that resemble a tube:

```mermaid
flowchart LR
    A[3D TRUS volume] --> B[Gaussian smoothing in mm]
    B --> C[3D Hessian and eigenvalues]
    C --> D[Tubeness response at each scale]
    D --> E[Geometric-mean scale fusion]
    E --> F[MPR response overlay]
    E --> G[Threshold at 0.4]
    G --> H[Connectivity metrics]
    G --> I[3D candidate point cloud]
```

The key choice is the physical scale `sigma`:

- a smaller scale preserves fine responses but is more sensitive to speckle;
- a larger scale produces smoother responses and can improve continuity, while
  also enhancing broader structures; and
- geometric-mean multi-scale fusion keeps responses that persist across every
  selected scale.

## Core method

`ProstateProject.compute_3d_sato_at_scale()` implements the enhancement:

1. Convert each scale in millimetres to a per-axis voxel sigma using the image
   spacing.
2. Smooth the volume and estimate the full 3D Hessian from numerical
   derivatives.
3. Sort Hessian eigenvalues by absolute magnitude and compute the retained
   Sato-inspired tube response.
4. Multiply single-scale response volumes and take their geometric mean.
5. Normalize the final response to `[0, 1]`.

A minimal use of the processing class looks like this:

```python
from ProstateProject import ProstateProject

project = ProstateProject("path/to/authorized_volume.gipl")
response = project.compute_3d_sato_at_scale(
    project.image,
    sigma_mm=0.5,
    alpha=0.25,
    multi_scale=[0.5, 1.0],
)
candidate_mask = response > 0.4
```

### Parameters that change the output

| Parameter | Role | Current example |
| --- | --- | --- |
| `sigma_mm` | Physical smoothing/feature scale | `0.5 mm` |
| `alpha` | Selectivity of the Hessian-eigenvalue ratio | `0.25` in the MPR viewer |
| `multi_scale` | Scales that must give a persistent response | `[0.5, 1.0] mm` |
| `threshold` | Converts the continuous response into candidate voxels | `0.4` |

The implementation uses a custom positive-eigenvalue branch and `sigma^2`
scale normalization. It is therefore more precise to call it a
**Sato-inspired Hessian response** than an exact reproduction of a standard
library's Sato filter.

## Quick start

Python 3.10–3.12 is tested in CI. Runtime dependency ranges are recorded in
`requirements.txt`; exact versions may vary within those compatible ranges.

```bash
git clone https://github.com/zjy5566/trus-urethra-enhancement-and-segmentation.git
cd trus-urethra-enhancement-and-segmentation

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

On Windows, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

### Add an authorized volume

With no positional argument, the entry point expects:

```text
trus-urethra-enhancement-and-segmentation/
├── case001_trus/
│   └── case001_trus.gipl
├── main.py
└── ...
```

Alternatively, pass any authorized SimpleITK-readable GIPL or NIfTI volume as
the positional argument. No source-code path edit is needed:

```bash
python main.py /absolute/or/relative/path/to/volume.gipl
```

Launching the script from a different working directory does not change the
default path. If the volume is missing, the program reports the expected path,
the explicit-input syntax, and the synthetic-demo option.

The raw TRUS volume is not distributed with this repository. Use only data you
are authorized to process.

### Run

```bash
python main.py
```

The 2D viewer opens first. After it is closed, the script runs the bundled
parameter sweep, prints ROI measurements, and opens the 3D candidate view. The
workflow displays results interactively; it does not automatically save masks,
figures, tables, or models.

### Run without medical data

The repository includes a deterministic phantom containing a dark curved tube
in synthetic texture. It exercises the real smoothing, Hessian, eigenvalue,
multi-scale fusion, normalization, and connectivity code without downloading
or reconstructing a patient image:

```bash
python main.py --demo
```

For a headless smoke test, including CI and remote machines, run:

```bash
python main.py --demo --no-gui
```

The phantom is a software test fixture, not an anatomical model and not
evidence of clinical segmentation accuracy.

## Using the application

### 1. Navigate the 2D MPR viewer

Running `main.py` first opens a four-panel MPR interface. The screenshot below
was captured after moving the **Slope** slider; at startup, the oblique panel is
blank until an orthogonal view is clicked or the slider is moved.

<a href="assets/mpr-viewer-navigation.png">
  <img src="assets/mpr-viewer-navigation.png" alt="Interactive MPR viewer with axial, coronal, sagittal, and oblique TRUS views, a Slope slider, and an Extract Feature button" width="100%">
</a>

- **Mouse wheel:** move through slices when the pointer is over the axial,
  coronal, or sagittal panel.
- **Click an orthogonal view:** choose a new 3D centre. The three orthogonal
  slices and the oblique reslice are updated around that location.
- **Slope slider:** rotate the oblique reslice plane from `-1.5` to `1.5`. The
  red line in the sagittal view shows the current plane orientation; it is not
  a urethra annotation.
- **Oblique panel:** displays the resampled plane; clicks inside this fourth
  panel are intentionally ignored.

This lets you move to the expected urethral region and inspect it from a plane
that is not limited to the three standard anatomical axes.

### 2. Extract and overlay tube-like features

Press **Extract Feature** to compute the multi-scale response using
`alpha = 0.25` and scales `[0.5, 1.0] mm`. The following screenshot shows one
interface state after the overlay has been enabled (its slope differs from the
navigation screenshot above):

<a href="assets/mpr-feature-overlay.png">
  <img src="assets/mpr-feature-overlay.png" alt="MPR viewer after feature extraction with coloured response overlays on all four TRUS views" width="100%">
</a>

The continuous response is drawn as a semi-transparent colour overlay on all
four views. Stronger responses appear toward the warmer end of the colour map.
Clicking an orthogonal panel recentres the slices and their overlays; moving the
**Slope** slider recomputes the oblique plane and its overlay.

### 3. Inspect the thresholded candidates in 3D

Close the MPR window to continue. `main.py` then runs the bundled parameter
sweep and ROI measurements before opening the 3D view. The displayed points are
the normalized multi-scale response above `0.4`, resampled to isotropic spacing
and randomly downsampled when necessary for interactive display.

The 3D window is generated from the automated `MultiScale_0.5_1` result, for
which the current script uses `alpha = 1.0`. The centre and slope selected in
the 2D viewer do not change the fixed 3D ROI.

| All thresholded candidates | Candidates inside the fixed ROI |
| :---: | :---: |
| [![Full 3D candidate point cloud with a red ROI box](assets/3d-candidates-full-volume.png)](assets/3d-candidates-full-volume.png) | [![3D candidate points isolated inside the red ROI box](assets/3d-candidates-isolated-roi.png)](assets/3d-candidates-isolated-roi.png) |
| **Isolate Urethra** shows only points inside the red box. | **Show All Tissue** restores the full candidate view. |

The red box is the retained case-specific region
`X = 42–50 mm`, `Y = 40–50 mm`, `Z = 20–50 mm`. The button filters the point
cloud by this ROI; it does not automatically identify or validate an anatomical
urethra segmentation.

## Code map

| Path | Purpose |
| --- | --- |
| `ProstateProject.py` | Volume loading, oblique reslicing, gradient baseline, and Hessian enhancement |
| `UrethraVisualizer.py` | Four-view MPR interface and response overlay |
| `utils.py` | ROI measurements, connectivity analysis, normalization, and 3D visualization |
| `main.py` | Example workflow, parameter sweep, console output, and 3D launch |
| `tests/` | Data-free metric, robustness, and synthetic-processing tests |
| `.github/workflows/ci.yml` | Tests on Python 3.10, 3.11, and 3.12 |
| `CONTRIBUTING.md` | Development and pull-request guidance |
| `CITATION.cff` | Repository citation metadata |
| `instructions.txt` | Original usage notes retained from the submitted project |
| `assets/` | MPR/3D software screenshots and the archived parameter-comparison montage |
| `SOURCE_CHECKSUMS.sha256` | Integrity record for the current runnable source files |
| `ORIGINAL_SOURCE_CHECKSUMS.sha256` | Hashes of the five unmodified submitted source files |

## Scope and limitations

- The example uses one volume and hard-coded starting coordinates and ROIs.
- Candidate segmentation is `response > 0.4`; it is not an automatically
  localized anatomical mask.
- There is no voxel-level reference segmentation or accuracy evaluation.
- ROI conversion and oblique-plane construction do not use the SimpleITK
  origin or direction matrix.
- The 3D output is a randomly subsampled point cloud, not surface or volume
  rendering.
- The Hessian decomposition can be CPU- and memory-intensive and requires a
  graphical desktop environment for the interactive views. The synthetic
  `--no-gui` path works in headless environments.
- The quantitative ROI is a retained case-specific prior and is not inferred
  from a new input volume.
- Current ROI metrics exclude target pixels from the local background sample.
  The paired BN comparison uses a two-sided test and reports improvement only
  when the significant mean change is a reduction.

<details>
<summary>Preserved-source and reproduction notes</summary>

The project started from the submitted source preserved by
`ORIGINAL_SOURCE_CHECKSUMS.sha256`. Subsequent repository maintenance added a
portable CLI, a synthetic demo, tests, input validation, safe empty-point-cloud
handling, and corrected ROI/statistical bookkeeping. The core smoothing,
Hessian construction, eigenvalue response, scale normalization, and
geometric-mean fusion formula remain unchanged.

The retained source still contains a few historical configuration differences:

- the MPR button uses `alpha = 0.25`, while `instructions.txt` says `1.0`;
- the automated multi-scale entries in `main.py` use `alpha = 1.0`, while the
  displayed parameter sweep labels the multi-scale examples as `0.25`; and
- the accompanying method description used a negative Hessian-eigenvalue
  convention, while the retained implementation selects the positive branch.

The archived parameter-comparison montage in `assets/` should therefore be
treated as a visual demonstration of the approach, not as proof that the
current script exactly regenerates every number shown in it.

Verify the current runnable files with:

```bash
shasum -a 256 -c SOURCE_CHECKSUMS.sha256
```

`ORIGINAL_SOURCE_CHECKSUMS.sha256` is the immutable record of the five submitted
source files. `SOURCE_CHECKSUMS.sha256` records the current maintained source
and test files, so modified files are expected to differ from the original
record.

</details>

## Data and license

The raw volume, full coursework report, assessment material, and submission
archive are excluded. The demonstration volume was verified byte-for-byte
against `case001_trus.gipl` contained in
[`cw/data/case001_trus.zip`](https://github.com/YipengHu/MPHY0030/blob/4f4c4521cf84250c5e503f7d45f8cd1ac663b08a/cw/data/case001_trus.zip)
from the public UCL MPHY0030 module repository at commit `4f4c452`. The
extracted GIPL file has SHA-256
`3974bcebc1f076b9c07b49ce9ecbeda3bd0e09fb4d6417603aeb83a92b7594df`.

The upstream repository does not currently declare a license, so public access
is not treated as permission to redistribute the volume. The raw GIPL remains
excluded from this repository. The software screenshots and archived montage
are retained as project documentation; they are not a reusable medical
dataset.

The independently authored Python source files are available under the
[`MIT License`](LICENSE). The MIT License applies to the source code only; it
does **not** cover the original GIPL volume, medical-image pixels or screenshots
in `assets/`, coursework materials, or third-party dependencies. See
[`NOTICE.md`](NOTICE.md) for provenance and the complete list of exclusions.

The images are intentionally published as project documentation, but their
presence does not place the underlying medical pixels under MIT. Any reuse must
follow the applicable terms of the upstream source.

## Testing and contributing

Install the development dependencies and run the data-free test suite:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

Bug reports and focused pull requests are welcome. See
[`CONTRIBUTING.md`](CONTRIBUTING.md). This is a research prototype and must not
be used for clinical diagnosis, treatment planning, or patient care.

## Background

- Sato Y, et al. [Three-dimensional multi-scale line filter for segmentation
  and visualization of curvilinear structures in medical
  images](https://doi.org/10.1016/S1361-8415(98)80009-1). 1998.
- Frangi AF, et al. [Multiscale vessel enhancement
  filtering](https://doi.org/10.1007/BFb0056195). 1998.
