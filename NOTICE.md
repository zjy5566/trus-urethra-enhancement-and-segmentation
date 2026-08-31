# Provenance and exclusions

The Python source and `instructions.txt` originated in the user's specified
submitted-project folder. No course prompt, full report, raw medical volume,
submission archive, cache, or AppleDouble file is included.

The current `main.py` contains one post-submission portability change: the GIPL
input is resolved relative to the script on Windows, macOS, and Linux, and a
missing input now raises `FileNotFoundError` instead of exiting silently. This
change does not alter the image-processing algorithm, parameters, or analysis.
The original and current source hashes are recorded separately in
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

These images are included only to document the software and its single-volume
output. They are not a reusable medical dataset, and their inclusion does not
grant rights to the underlying course-provided TRUS volume. The source volume's
redistribution terms have not been independently verified.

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

It does not apply to the original GIPL volume, medical-image pixels, screenshots
or the report montage in `assets/`, coursework or assessment materials,
third-party dependencies, or any other externally owned material. The images
in `assets/` are provided for project documentation only and are not licensed
for reuse or redistribution. Their inclusion does not grant rights to the
underlying course-provided TRUS volume.
