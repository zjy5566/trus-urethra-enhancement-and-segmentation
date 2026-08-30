# TRUS Urethra Enhancement and Segmentation

A classical 3D image-processing pipeline for enhancing tube-like prostatic
urethra candidates in transrectal ultrasound (TRUS), selecting candidate voxels
with a fixed threshold, and exploring the result in multiplanar and 3D views.

> [!IMPORTANT]
> This is a single-volume research and teaching demonstration. “Segmentation”
> here means threshold-based candidate selection from a normalized feature map;
> it is not a trained semantic-segmentation model, a ground-truth-validated
> anatomical mask, or software for clinical decision-making.

## Overview

The project was developed to investigate whether second-order, Hessian-based
image features can make a faint tubular structure easier to inspect in noisy,
low-contrast 3D TRUS. It provides:

- loading of a GIPL or another scalar volume readable by SimpleITK;
- a Gaussian-smoothed 3D gradient-magnitude baseline;
- a custom Sato-inspired tubeness response at one or more physical scales;
- geometric-mean fusion across scales;
- an interactive Matplotlib viewer with axial, coronal, sagittal, and oblique
  views;
- ROI-level CNR, Weber contrast, background variability, and 3D connectivity
  measurements; and
- a thresholded 3D candidate point cloud with a case-specific ROI toggle.

```mermaid
flowchart LR
    A[Authorized 3D TRUS volume] --> B[SimpleITK loading]
    B --> C[Gradient baseline]
    B --> D[Spacing-aware Gaussian smoothing]
    D --> E[3D Hessian eigenvalues]
    E --> F[Single-scale tubeness response]
    F --> G[Geometric-mean multiscale fusion]
    C --> H[ROI metrics and comparison]
    G --> H
    G --> I[Threshold at 0.4]
    I --> J[Candidate voxels and 26-connected components]
    B --> K[Orthogonal and oblique MPR]
    G --> K
    I --> L[Interactive 3D point cloud]
```

## Representative coursework result

<a href="assets/coursework-report-results.png">
  <img src="assets/coursework-report-results.png" alt="Single-volume ablation metrics, orthogonal TRUS views with feature-response overlays, and thresholded 3D candidate point clouds" width="100%">
</a>

*Figure 1 from the coursework report, composited onto a white background for
readability. The montage shows parameter/metric comparisons, original TRUS
views and normalized response overlays, and thresholded 3D candidate voxels in
a case-specific ROI. Threshold = 0.4. These are single-volume feature responses
and candidate structures, not ground-truth urethra masks or segmentation-accuracy
results. The source medical volume is not included in this repository.*

## Method

### Gradient baseline

The baseline applies Gaussian smoothing at `sigma = 1.0 mm`, computes the 3D
gradient with voxel spacing taken into account, and normalizes the gradient
magnitude by its global maximum.

### Custom Sato-inspired response

For each selected scale, the implementation:

1. converts the scale in millimetres to a per-axis voxel sigma;
2. smooths the volume with a 3D Gaussian filter;
3. estimates the Hessian from numerical first and second derivatives;
4. sorts its eigenvalues by absolute magnitude;
5. retains the positive `lambda_2`/`lambda_3` branch used by the submitted
   source; and
6. applies scale normalization by `sigma^2` before global normalization.

The implemented single-scale response is:

```text
R_sigma = lambda_3 * clip(lambda_2 / (lambda_3 + epsilon), 0, 1)^alpha * sigma^2
```

for `lambda_2 > 0` and `lambda_3 > 0`; it is zero elsewhere. This is best
described as a custom, Sato-inspired Hessian response rather than an exact
reimplementation of a standard library filter.

For scales `sigma_1 ... sigma_n`, the code fuses responses with a voxel-wise
geometric mean:

```text
R_multi = (R_sigma_1 * ... * R_sigma_n)^(1/n)
```

This emphasizes responses that persist across every selected scale, rather
than taking the maximum response over scales.

### Candidate segmentation and measurements

The normalized response is converted to candidate voxels with
`response > 0.4`. Within the retained case-specific ROIs, the project reports:

| Metric | Definition | Direction |
| --- | --- | --- |
| CNR | `abs(mu_target - mu_background) / sigma_background` | Higher is better |
| Weber contrast | `abs(mu_target - mu_background) / mu_background` | Higher is better |
| Background noise (BN) | `sigma_background / mu_background` | Lower is better |
| Largest connected region (LCR) | Largest 26-connected candidate component / all candidate voxels | Higher is better |

These are enhancement, background-variability, and connectivity measurements.
They are not Dice, IoU, sensitivity, or other ground-truth segmentation metrics.

## Reported single-volume ablation

The following values are transcribed from the original report. Bold values are
the best values according to the stated direction of each metric; the BN
emphasis is corrected from the report while the underlying number is unchanged.

| Exp. | Reported configuration | CNR ↑ | Contrast ↑ | BN ↓ | LCR ↑ |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | Gradient baseline, `sigma = 1` | 0.0339 | 0.0216 | **0.6368** | 0.0000 |
| 2 | `sigma = 0.25`, `alpha = 0.25` | 0.0466 | 0.1032 | 2.2124 | 0.1818 |
| 3 | `sigma = 0.5`, `alpha = 0.25` | **0.0623** | 0.1363 | 2.1864 | 0.5647 |
| 4 | `sigma = 1`, `alpha = 0.25` | 0.0444 | 0.0956 | 2.1535 | **0.6403** |
| 5 | `sigma = 1.5`, `alpha = 0.25` | 0.0514 | 0.1105 | 2.1507 | 0.0000 |
| 6 | `sigma = 0.5`, `alpha = 0.5` | 0.0589 | 0.1305 | 2.2174 | 0.5689 |
| 7 | `sigma = 0.5`, `alpha = 1` | 0.0505 | 0.1218 | 2.4136 | 0.3639 |
| 8 | `sigma = {0.5, 1}`, `alpha = 0.25` | 0.0562 | **0.2649** | 4.7169 | 0.4146 |
| 9 | `sigma = {0.25, 0.5, 1}`, `alpha = 0.25` | 0.0598 | 0.1968 | 3.2922 | 0.4733 |

On this demonstration volume, Experiment 3 had the highest CNR, Experiment 4
the highest LCR, and Experiment 8 the highest Weber contrast. BN is defined as
lower-is-better, so Experiment 8's `4.7169` does **not** support the report's
written claim of superior noise suppression.

The report also recorded a slice-wise paired comparison of BN between the
gradient baseline and the two-scale response (`t = 47.99`,
`p = 6.17e-17`). This is an exploratory within-volume calculation over adjacent
slices, not a subject-level statistical test. The submitted code declares an
“improvement” whenever `p < 0.05` without checking the direction of change, so
the p-value should not be interpreted as clinical or segmentation superiority.

## Installation

Python 3 and a desktop environment capable of displaying Matplotlib windows are
required. Dependency versions are intentionally not pinned in the retained
coursework environment.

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

## Data layout

The raw coursework volume is deliberately excluded. Use only a medical volume
that you are authorized to process and place it locally as follows:

```text
trus-urethra-enhancement-and-segmentation/
├── case001_trus/
│   └── case001_trus.gipl
├── main.py
└── ...
```

The preserved entry point uses the original Windows-style path:

```python
FILE = r".\case001_trus\case001_trus.gipl"
```

On macOS or Linux, change that line in a local working copy to a portable path
such as:

```python
FILE = os.path.join("case001_trus", "case001_trus.gipl")
```

The script exits without a message when this path does not exist. Editing an
original source file will also make the corresponding preserved-source checksum
fail, as expected.

## Run the pipeline

```bash
python main.py
```

The runtime sequence is:

1. The 2D MPR window opens.
2. Scroll within an orthogonal view to change slices.
3. Click an axial, coronal, or sagittal view to recenter the oblique slice.
4. Move the **Slope** slider to rotate the oblique plane.
5. Click **Extract Feature** to compute and overlay the continuous tubeness map.
6. Close the MPR window to start the nine-configuration ablation study.
7. Inspect the metrics table and exploratory BN paired test in the terminal.
8. Use the final 3D window to switch between all thresholded candidates and the
   fixed ROI with **Isolate Urethra** / **Show All Tissue**.

The program displays interactive windows and terminal output. It does not save
a mask, image, CSV file, or model automatically.

## Reproducibility notes

The original source files are preserved byte-for-byte, including several
historical inconsistencies between the report, `instructions.txt`, and the
current code:

| Context | Parameters or convention |
| --- | --- |
| MPR **Extract Feature** button in `UrethraVisualizer.py` | scales `[0.5, 1.0]`, `alpha = 0.25` |
| MPR description in `instructions.txt` | scales `[0.5, 1.0]`, `alpha = 1.0` |
| Current automated multi-scale entries in `main.py` | three scales first, then two scales; both use `alpha = 1.0` |
| Reported Experiments 8 and 9 | two scales first, then three scales; both labelled `alpha = 0.25` |
| Report formula | negative Hessian-eigenvalue branch |
| Current Python implementation | positive Hessian-eigenvalue branch |

Therefore, the report table and figure above are archived coursework results;
they should not be presented as an exact rerun of the current source without
first reconciling these settings and documenting the revision.

## Repository structure

| Path | Purpose |
| --- | --- |
| `main.py` | Entry point, parameter sweep, metric table, exploratory paired test, and 3D launch |
| `ProstateProject.py` | Volume loading, oblique reslicing, gradient baseline, and Hessian response |
| `UrethraVisualizer.py` | Interactive four-view Matplotlib MPR interface |
| `utils.py` | ROI metrics, connectivity analysis, normalization, and 3D point-cloud view |
| `instructions.txt` | Original submission instructions, retained unchanged |
| `requirements.txt` | Direct Python dependencies |
| `SOURCE_CHECKSUMS.sha256` | Checksums for the five original submission files |
| `assets/coursework-report-results.png` | White-background rendering of the report's result montage |
| `NOTICE.md` | Authorship, provenance, third-party, and data notices |
| `LICENSE_PENDING.md` | Current no-license status and unresolved publication conditions |

Verify the preserved original files on macOS or Linux with:

```bash
shasum -a 256 -c SOURCE_CHECKSUMS.sha256
```

## Limitations

- Results come from one demonstration volume and case-specific coordinates.
- The initial indices, physical ROI bounds, voxel ROI, and threshold `0.4` are
  hard-coded for the original case; smaller or differently positioned volumes
  can produce empty regions or out-of-range indices.
- No voxel-level reference mask, Dice/IoU evaluation, external test set, or
  automatic anatomical localization is provided.
- ROI conversion and oblique-plane construction do not incorporate the
  SimpleITK origin or direction matrix.
- The slice-wise paired test uses adjacent slices from one volume, which are not
  independent subject samples.
- The largest-component “length” is only its Z-axis span, not a centerline or
  anatomical urethral length.
- The 3D view is a randomly subsampled scatter plot, not a surface or volume
  rendering; repeated displays may use different sampled points.
- The Hessian decomposition can be CPU- and memory-intensive, dependencies are
  unpinned, and no timing or frame-rate benchmark is included.
- The workflow requires a graphical environment and has no automated tests or
  export pipeline.

## Data, provenance, and license status

The four Python files and `instructions.txt` were copied byte-for-byte from the
specified submitted-project folder. The raw GIPL volume, full report, course
prompt, and submission archive are not included. The result montage is included
only as documentation of the author's report; it is not a reusable medical
dataset and does not grant rights to the underlying course-provided volume.

No open-source license is currently granted. Public visibility of this
repository does not by itself grant permission to copy, modify, or redistribute
the code or report figure. See [`NOTICE.md`](NOTICE.md) and
[`LICENSE_PENDING.md`](LICENSE_PENDING.md) before reuse.

## References

1. Sato Y, et al. [Three-dimensional multi-scale line filter for segmentation
   and visualization of curvilinear structures in medical
   images](https://doi.org/10.1016/S1361-8415(98)80009-1). *Medical Image
   Analysis*. 1998;2(2):143–168.
2. Frangi AF, et al. [Multiscale vessel enhancement
   filtering](https://doi.org/10.1007/BFb0056195). *MICCAI*. 1998:130–137.
3. Lorenz C, et al. [A multi-scale line filter with automatic scale selection
   based on the Hessian matrix for medical image
   segmentation](https://doi.org/10.1007/BFb0029242). *CVRMed-MRCAS*. 1997.
4. Michailovich OV, Tannenbaum A. [Despeckling of medical ultrasound
   images](https://doi.org/10.1109/TUFFC.2006.1588392). *IEEE Transactions on
   Ultrasonics, Ferroelectrics, and Frequency Control*. 2006;53(1):64–78.
