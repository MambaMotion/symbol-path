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

## Angle bracket

`angle_bracket.py` builds the angle bracket, projects the top, front, and right-side views with the CAD kernel, and writes `drawings/angle-bracket.svg`.

From the repository root:

```bash
python3 cad/angle_bracket.py
```

## Pipe flange

`pipe_flange.py` builds the slip-on plate flange, projects the top and right-side views, cuts a full section for the front view, and writes `drawings/pipe-flange.svg`.

From the repository root:

```bash
python3 cad/pipe_flange.py
```

## Locator block

`locator_block.py` builds the stepped locator block, projects the top, front, and right-side views with the CAD kernel, and writes `drawings/locator-block.svg`.

From the repository root:

```bash
python3 cad/locator_block.py
```
