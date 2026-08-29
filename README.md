# TRUS Urethra Enhancement and Segmentation

The project enhances tube-like urethral candidates in TRUS volumes and derives
a threshold-based candidate segmentation for quantitative analysis and 2D/3D
visualization. It is not a trained or clinically validated segmentation model.

This is a source-preserving, data-free staging copy of the original project in:

```text
MPHY0030_Programming Foundations for Medical Image Analysis/cw2/cw2
```

The four Python files and `instructions.txt` are copied byte-for-byte from that
folder. Their names, structure, logic, comments, defaults, case-specific
coordinates, and statistical analysis have not been reorganized or rewritten.
See `SOURCE_CHECKSUMS.sha256` for the recorded source hashes.

## Included original files

- `main.py`
- `ProstateProject.py`
- `UrethraVisualizer.py`
- `utils.py`
- `instructions.txt`

The original `instructions.txt` contains the installation and execution notes.
Install the retained direct dependencies with:

```bash
python -m pip install -r requirements.txt
```

## Data is intentionally excluded

The submitted `case001_trus/case001_trus.gipl` volume and `report.pdf` are not
included. They remain in the private coursework folder. Only use a volume that
you are authorized to process.

`main.py` still contains the original Windows-style relative path
`\.\case001_trus\case001_trus.gipl`. This was deliberately preserved rather
than silently changing the submitted code. A local authorized data copy must
match the expected layout, or the path must be adjusted in a future, separately
reviewed revision.

## Important limitations

- The viewer contains coordinates chosen for the original case.
- ROI measurements and the slice-wise paired t-test are preserved exactly as
  submitted; they should not be treated as a validated subject-level study.
- This code is for research/education and is not validated for clinical use.
- Public release still requires resolution of the course-sharing and licensing
  conditions in `LICENSE_PENDING.md`.
