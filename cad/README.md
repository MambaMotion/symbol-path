# CAD models

CadQuery scripts that model each part and write its SVG print.

## Mounting plate

`mounting_plate.py` builds the mounting plate, projects the top, front, and right-side views with the CAD kernel, and writes `drawings/mounting-plate.svg`.

From the repository root:

```bash
python3 -m pip install -r cad/requirements.txt
python3 cad/mounting_plate.py
```

The script is safe to rerun. It overwrites the SVG from the same model each time.
