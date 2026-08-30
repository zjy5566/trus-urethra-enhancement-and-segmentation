# TRUS Urethra Enhancement and Segmentation

A compact 3D image-processing workflow for highlighting tube-like urethral
candidates in transrectal ultrasound (TRUS), inspecting them in multiplanar
views, and selecting candidate voxels for 3D visualization.

This repository shares the **processing approach and visualization tools**. The
output is a normalized feature-response map and a fixed-threshold candidate
mask—not a trained model, a ground-truth urethra annotation, or a clinically
validated segmentation.

<a href="assets/coursework-report-results.png">
  <img src="assets/coursework-report-results.png" alt="Original TRUS views, gradient and Hessian-response overlays, and thresholded 3D urethral candidate point clouds" width="100%">
</a>

*Example output from one 3D TRUS volume. The top row shows the original views;
the following rows show the gradient baseline, a single-scale Hessian response,
and a multi-scale response. The plots on the right show candidate voxels above
`0.4` inside the red case-specific ROI. Click the image for the full-resolution
version.*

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

## What the example shows

| View | What to look for |
| --- | --- |
| Original TRUS | The candidate structure is faint relative to speckle and surrounding tissue |
| Gradient baseline | Tissue boundaries are visible, but the response is edge-heavy and sensitive to background texture |
| Single-scale response | The selected physical scale produces a smoother, more connected tube-like response |
| Multi-scale response | Features that persist across scales remain visible, with a trade-off between local contrast and background response |
| Thresholded 3D view | Candidate distribution and continuity can be inspected inside the fixed red ROI |

The enhancement map makes tube-like candidates easier to follow across
coronal, sagittal, and oblique views. Thresholding then turns the continuous
response into a 3D candidate set for connectivity and ROI inspection. This is
a visual demonstration on one volume, not a segmentation benchmark.

## Interactive views

The Matplotlib interface provides:

- synchronized axial, coronal, and sagittal views;
- click-to-recenter navigation;
- mouse-wheel slice browsing;
- an adjustable oblique reslice plane;
- a semi-transparent feature-response overlay; and
- a 3D thresholded point cloud that can switch between all candidates and the
  fixed urethral ROI.

The viewer's **Extract Feature** button uses `alpha = 0.25` and scales
`[0.5, 1.0] mm`.

## Quick start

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

The original entry point expects:

```text
trus-urethra-enhancement-and-segmentation/
├── case001_trus/
│   └── case001_trus.gipl
├── main.py
└── ...
```

`main.py` resolves the input relative to its own location:

```python
project_dir = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(project_dir, "case001_trus", "case001_trus.gipl")
```

No path edit is required on Windows, macOS, or Linux, and launching the script
from a different working directory does not change which file is loaded. If the
volume is missing, the program now reports the full expected path instead of
exiting silently.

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

## Code map

| Path | Purpose |
| --- | --- |
| `ProstateProject.py` | Volume loading, oblique reslicing, gradient baseline, and Hessian enhancement |
| `UrethraVisualizer.py` | Four-view MPR interface and response overlay |
| `utils.py` | ROI measurements, connectivity analysis, normalization, and 3D visualization |
| `main.py` | Example workflow, parameter sweep, console output, and 3D launch |
| `instructions.txt` | Original usage notes retained from the submitted project |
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
  graphical desktop environment.

<details>
<summary>Preserved-source and reproduction notes</summary>

The processing implementation and `instructions.txt` are retained from the
submitted project. `main.py` has one documented portability change: its input
path is now resolved relative to the script and a missing file raises a clear
error. The algorithm, parameters, workflow, and outputs were not changed.

The retained source still contains a few historical configuration differences:

- the MPR button uses `alpha = 0.25`, while `instructions.txt` says `1.0`;
- the automated multi-scale entries in `main.py` use `alpha = 1.0`, while the
  displayed parameter sweep labels the multi-scale examples as `0.25`; and
- the accompanying method description used a negative Hessian-eigenvalue
  convention, while the retained implementation selects the positive branch.

The example image should therefore be treated as a visual demonstration of the
approach, not as proof that the current script exactly regenerates every number
shown in the montage.

Verify the current runnable files with:

```bash
shasum -a 256 -c SOURCE_CHECKSUMS.sha256
```

`ORIGINAL_SOURCE_CHECKSUMS.sha256` preserves the hashes from before the path
fix. The `main.py` entry is expected to differ; the other four entries remain
identical.

</details>

## Data and license

The raw volume, full coursework report, assessment material, and submission
archive are excluded. The displayed montage is retained only to demonstrate
the method's output and is not a reusable medical dataset.

No open-source license is currently granted. See [`NOTICE.md`](NOTICE.md) and
[`LICENSE_PENDING.md`](LICENSE_PENDING.md) before reuse.

## Background

- Sato Y, et al. [Three-dimensional multi-scale line filter for segmentation
  and visualization of curvilinear structures in medical
  images](https://doi.org/10.1016/S1361-8415(98)80009-1). 1998.
- Frangi AF, et al. [Multiscale vessel enhancement
  filtering](https://doi.org/10.1007/BFb0056195). 1998.
