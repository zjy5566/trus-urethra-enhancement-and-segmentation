# Contributing

English | [简体中文](CONTRIBUTING.zh-CN.md)

Bug reports, documentation corrections, and focused improvements are welcome.

## Development setup

Use Python 3.10–3.12 and create an isolated environment:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest
python main.py --demo --no-gui
```

On Windows, activate the environment with `.venv\Scripts\Activate.ps1`.

## Pull requests

- Keep changes focused and explain any algorithmic or parameter changes.
- Add or update data-free tests for processing changes.
- Do not commit medical volumes, patient identifiers, coursework assessment
  material, or model/data files whose redistribution terms are unclear.
- Do not replace the preserved original-source checksum record.
- Confirm `python -m pytest` and `python main.py --demo --no-gui` pass.

By contributing code, you agree that your contribution may be distributed
under the repository's MIT License. This does not change the separate rights
status of medical data or documentation images described in `NOTICE.md`.
