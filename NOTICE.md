# Provenance and exclusions

English | [简体中文](NOTICE.zh-CN.md)

The original Python source and `instructions.txt` originated in the user's
specified submitted-project folder. No course prompt, full report, raw medical
volume, submission archive, cache, or AppleDouble file is included.

The maintained repository adds a portable input CLI, a deterministic synthetic
demo, data-free tests, input validation, robust handling of empty point clouds,
and corrections to ROI-background sampling and statistical interpretation.
These maintenance changes do not alter the core smoothing, Hessian,
eigenvalue-response, scale-normalization, or multi-scale-fusion formula. The
original and current source hashes are recorded separately in
`ORIGINAL_SOURCE_CHECKSUMS.sha256` and `SOURCE_CHECKSUMS.sha256`.

`assets/coursework-report-results.png` is the author's Figure 1 from the
coursework report. Its transparent background was composited onto white for
reliable display; the scientific content, labels, values, and medical-image
pixels were not otherwise altered. The figure contains no visible name,
student identifier, patient identifier, or case identifier.

The following images are screenshots captured from the author's software while
processing the same demonstration volume:

- `assets/mpr-viewer-navigation.png`
- `assets/mpr-feature-overlay.png`
- `assets/3d-candidates-full-volume.png`
- `assets/3d-candidates-isolated-roi.png`

The two MPR screenshots were proportionally resized for README delivery. The
screenshots contain no visible name, student identifier, patient identifier, or
case identifier.

These images are intentionally published to document the software and its
single-volume output. They are not a reusable medical dataset, and their
inclusion does not place the underlying pixels under the MIT code license. The
demonstration volume was verified byte-for-byte against `case001_trus.gipl`
inside `cw/data/case001_trus.zip` in the public UCL MPHY0030 module repository
at commit `4f4c4521cf84250c5e503f7d45f8cd1ac663b08a`:

- https://github.com/YipengHu/MPHY0030/blob/4f4c4521cf84250c5e503f7d45f8cd1ac663b08a/cw/data/case001_trus.zip
- extracted GIPL SHA-256:
  `3974bcebc1f076b9c07b49ce9ecbeda3bd0e09fb4d6417603aeb83a92b7594df`

The upstream repository does not currently declare a license. Public access is
therefore not treated as permission to redistribute the raw volume, which is
not included here. Reuse of medical-image pixels and derived screenshots
remains subject to the applicable upstream terms.

## Authorship statement

The repository owner independently completed and is the sole author of the
retained student-authored Python source. The original disclosure concerning
use of Google Gemini 2.0 Flash records tool assistance; it does not change this
authorship statement.

This authorship statement applies only to the retained student-authored Python
code. It does not claim ownership of course materials, medical data, third-party
software, or any other externally owned material, and it does not itself grant
permission for public distribution.

The source itself contains its original disclosure concerning assistance from
Google Gemini 2.0 Flash. That disclosure has not been edited.

NumPy, SciPy, Matplotlib, and SimpleITK are external dependencies and are not
vendored here. Each remains governed by its own license.

## License scope

The MIT License in `LICENSE` applies only to the following independently
authored Python source files:

- `ProstateProject.py`
- `UrethraVisualizer.py`
- `main.py`
- `utils.py`
- `tests/test_processing.py`

It does not apply to the original GIPL volume, medical-image pixels, screenshots
or the report montage in `assets/`, coursework or assessment materials,
third-party dependencies, or any other externally owned material. The images
in `assets/` are provided for project documentation; their reuse and
redistribution are governed by the applicable source-data terms rather than
the repository's MIT code license.
