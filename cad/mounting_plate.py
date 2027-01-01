#!/usr/bin/env python3
"""Model the Symbol Path mounting plate and write its orthographic print.

Rerun from the repository root:

    python3 cad/mounting_plate.py

The script builds one CadQuery solid, projects the top, front, and right-side
views with the CAD kernel hidden-line algorithm, then writes
drawings/mounting-plate.svg.
"""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepLib import BRepLib
from OCP.GeomAbs import GeomAbs_Circle, GeomAbs_Line
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS

ROOT = Path(__file__).resolve().parents[1]
DRAWING_PATH = ROOT / "drawings" / "mounting-plate.svg"

# Part sizes, inches. Origin is the front-left-bottom corner.
# X = width (left to right), Y = depth (front to back), Z = thickness (up).
WIDTH = 6.0
DEPTH = 4.0
THICKNESS = 1.0
BOLT_DIA = 0.5
BOLT_EDGE = 0.75
BOLT_PITCH_X = 4.5
BOLT_PITCH_Y = 2.5
CENTER_DIA = 1.0
CENTER_X = WIDTH / 2.0
CENTER_Y = DEPTH / 2.0

BOLT_HOLES = (
    (BOLT_EDGE, BOLT_EDGE),
    (BOLT_EDGE + BOLT_PITCH_X, BOLT_EDGE),
    (BOLT_EDGE, BOLT_EDGE + BOLT_PITCH_Y),
    (BOLT_EDGE + BOLT_PITCH_X, BOLT_EDGE + BOLT_PITCH_Y),
)

# Sheet layout. 1 drawing unit = 1 mm. ANSI B landscape, scale 1:1.
SHEET_W = 17.0 * 25.4
SHEET_H = 11.0 * 25.4
MM = 25.4  # millimetres per inch at 1:1
BORDER = 10.0

# Screen rendering weights. Kept at the ASME 2:1 ratio, raised from the
# 0.3 / 0.6 paper minimums so thin lines stay visible when the ANSI B sheet
# is scaled to a phone.
THIN = 0.5
THICK = 1.0
HIDDEN_DASH = 6.0
HIDDEN_GAP = 1.6
CENTER_LONG = 19.0
CENTER_SHORT = 3.0
CENTER_GAP = 1.6

EXT_GAP = 1.5
EXT_OVER = 3.0
DIM_FIRST = 12.0
DIM_STEP = 8.0
ARROW_LEN = 3.6
ARROW_WID = 1.2
TEXT_H = 3.4
CENTER_EXT = 3.2  # about 1/8 in past a hole or the part

# View placement, SVG coordinates (Y down).
FRONT_LEFT = 68.0
FRONT_BOTTOM = 194.0
VIEW_GAP = 46.0


def build_mounting_plate() -> cq.Workplane:
    """Return the mounting-plate solid."""
    plate = cq.Workplane("XY").box(WIDTH, DEPTH, THICKNESS, centered=(False, False, False))
    for x, y in BOLT_HOLES:
        cutter = (
            cq.Workplane("XY")
            .transformed(offset=(x, y, -0.05))
            .circle(BOLT_DIA / 2.0)
            .extrude(THICKNESS + 0.1)
        )
        plate = plate.cut(cutter)
    through = (
        cq.Workplane("XY")
        .transformed(offset=(CENTER_X, CENTER_Y, -0.05))
        .circle(CENTER_DIA / 2.0)
        .extrude(THICKNESS + 0.1)
    )
    return plate.cut(through)


def _compound_edges(compound) -> list:
    edges = []
    if compound is None or compound.IsNull():
        return edges
    explorer = TopExp_Explorer(compound, TopAbs_EDGE)
    while explorer.More():
        edges.append(TopoDS.Edge_s(explorer.Current()))
        explorer.Next()
    return edges


def project_view(shape, direction: tuple[float, float, float]) -> dict:
    """Project one view. Visible and hidden edges come from the CAD kernel."""
    hlr = HLRBRep_Algo()
    hlr.Add(shape.wrapped)
    hlr.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(), gp_Dir(*direction))))
    hlr.Update()
    hlr.Hide()
    hlr_shapes = HLRBRep_HLRToShape(hlr)

    groups = {
        "visible": [
            hlr_shapes.VCompound(),
            hlr_shapes.Rg1LineVCompound(),
            hlr_shapes.OutLineVCompound(),
        ],
        "hidden": [
            hlr_shapes.HCompound(),
            hlr_shapes.OutLineHCompound(),
            hlr_shapes.Rg1LineHCompound(),
        ],
    }
    result = {"visible": [], "hidden": []}
    for kind, compounds in groups.items():
        for compound in compounds:
            if compound is None or compound.IsNull():
                continue
            BRepLib.BuildCurves3d_s(compound, 1.0e-5)
            for edge in _compound_edges(compound):
                result[kind].append(edge)
    return result


def _sample_edge(edge, count: int = 24) -> list[tuple[float, float]]:
    curve = BRepAdaptor_Curve(edge)
    u0 = curve.FirstParameter()
    u1 = curve.LastParameter()
    points = []
    for i in range(count + 1):
        u = u0 + (u1 - u0) * i / count
        p = curve.Value(u)
        points.append((p.X(), p.Y()))
    return points


def _almost(a: float, b: float, tol: float = 1.0e-4) -> bool:
    return abs(a - b) <= tol


def _dist(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


@dataclass(frozen=True)
class Segment:
    x1: float
    y1: float
    x2: float
    y2: float

    def key(self) -> tuple:
        a = (round(self.x1, 4), round(self.y1, 4))
        b = (round(self.x2, 4), round(self.y2, 4))
        return tuple(sorted((a, b)))

    def length(self) -> float:
        return math.hypot(self.x2 - self.x1, self.y2 - self.y1)

    def is_horizontal(self) -> bool:
        return _almost(self.y1, self.y2, 1.0e-3)

    def is_vertical(self) -> bool:
        return _almost(self.x1, self.x2, 1.0e-3)


@dataclass(frozen=True)
class Circle2:
    cx: float
    cy: float
    r: float

    def key(self) -> tuple:
        return (round(self.cx, 4), round(self.cy, 4), round(self.r, 4))


def classify_edge(edge) -> Segment | Circle2 | None:
    curve = BRepAdaptor_Curve(edge)
    kind = curve.GetType()
    if kind == GeomAbs_Circle:
        circle = curve.Circle()
        # Full circles used for holes project with coincident ends.
        p0 = curve.Value(curve.FirstParameter())
        p1 = curve.Value(curve.LastParameter())
        if _dist((p0.X(), p0.Y()), (p1.X(), p1.Y())) <= 1.0e-4:
            return Circle2(circle.Location().X(), circle.Location().Y(), circle.Radius())
    points = _sample_edge(edge)
    start, end = points[0], points[-1]
    if _dist(start, end) <= 1.0e-6:
        return None
    # Treat a projected curve as a line when every sample lies on the chord.
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    chord = math.hypot(dx, dy)
    for px, py in points[1:-1]:
        cross = abs((px - start[0]) * dy - (py - start[1]) * dx) / chord
        if cross > 2.0e-3:
            return None
    return Segment(start[0], start[1], end[0], end[1])


def unique_geometry(edges: list) -> tuple[list[Segment], list[Circle2]]:
    segments: dict[tuple, Segment] = {}
    circles: dict[tuple, Circle2] = {}
    for edge in edges:
        item = classify_edge(edge)
        if isinstance(item, Segment) and item.length() > 1.0e-4:
            segments[item.key()] = item
        elif isinstance(item, Circle2):
            circles[item.key()] = item
    return list(segments.values()), list(circles.values())


def _on_segment(seg: Segment, point: tuple[float, float], tol: float = 2.0e-3) -> bool:
    if seg.length() <= tol:
        return _dist((seg.x1, seg.y1), point) <= tol
    dx = seg.x2 - seg.x1
    dy = seg.y2 - seg.y1
    t = ((point[0] - seg.x1) * dx + (point[1] - seg.y1) * dy) / (seg.length() ** 2)
    if t < -tol or t > 1.0 + tol:
        return False
    proj = (seg.x1 + t * dx, seg.y1 + t * dy)
    return _dist(proj, point) <= tol


def hidden_lies_on_visible(hidden: Segment, visible: list[Segment]) -> bool:
    for vis in visible:
        if _on_segment(vis, (hidden.x1, hidden.y1)) and _on_segment(vis, (hidden.x2, hidden.y2)):
            return True
    return False


def merge_collinear(segments: list[Segment]) -> list[Segment]:
    """Join touching or overlapping hidden pieces that lie on the same line."""
    horiz: dict[float, list[tuple[float, float]]] = defaultdict(list)
    vert: dict[float, list[tuple[float, float]]] = defaultdict(list)
    other: list[Segment] = []
    for seg in segments:
        if seg.is_horizontal():
            y = round((seg.y1 + seg.y2) / 2.0, 4)
            horiz[y].append(tuple(sorted((seg.x1, seg.x2))))
        elif seg.is_vertical():
            x = round((seg.x1 + seg.x2) / 2.0, 4)
            vert[x].append(tuple(sorted((seg.y1, seg.y2))))
        else:
            other.append(seg)

    merged: list[Segment] = []
    for y, spans in horiz.items():
        for a, b in _merge_spans(spans):
            merged.append(Segment(a, y, b, y))
    for x, spans in vert.items():
        for a, b in _merge_spans(spans):
            merged.append(Segment(x, a, x, b))
    merged.extend(other)
    return merged


def _merge_spans(spans: list[tuple[float, float]], tol: float = 1.0e-3) -> list[tuple[float, float]]:
    if not spans:
        return []
    ordered = sorted(spans)
    out = [ordered[0]]
    for start, end in ordered[1:]:
        last_start, last_end = out[-1]
        if start <= last_end + tol:
            out[-1] = (last_start, max(last_end, end))
        else:
            out.append((start, end))
    return out


def clean_view(raw: dict) -> dict:
    vis_segs, vis_circles = unique_geometry(raw["visible"])
    hid_segs, hid_circles = unique_geometry(raw["hidden"])
    vis_circle_keys = {c.key() for c in vis_circles}
    hid_circles = [c for c in hid_circles if c.key() not in vis_circle_keys]
    hid_segs = [s for s in hid_segs if not hidden_lies_on_visible(s, vis_segs)]
    hid_segs = merge_collinear(hid_segs)
    vis_segs = merge_collinear(vis_segs)
    return {
        "visible_segments": vis_segs,
        "visible_circles": vis_circles,
        "hidden_segments": hid_segs,
        "hidden_circles": hid_circles,
    }


# --- SVG helpers -----------------------------------------------------------

class Sheet:
    def __init__(self) -> None:
        self.parts: list[str] = []
        self.counts: dict[str, int] = defaultdict(int)

    def add(self, markup: str) -> None:
        self.parts.append(markup)

    def line(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        line_type: str,
        *,
        feature: str | None = None,
        dash: str | None = None,
        thick: bool = False,
    ) -> None:
        attrs = [
            f'x1="{x1:.3f}"',
            f'y1="{y1:.3f}"',
            f'x2="{x2:.3f}"',
            f'y2="{y2:.3f}"',
            f'stroke="#111"',
            f'stroke-width="{THICK if thick else THIN}"',
            'stroke-linecap="butt"',
            'fill="none"',
            f'data-line-type="{line_type}"',
        ]
        if feature:
            attrs.append(f'data-feature="{feature}"')
        if dash:
            attrs.append(f'stroke-dasharray="{dash}"')
        self.add(f"<line {' '.join(attrs)} />")
        self.counts[line_type] += 1

    def circle(
        self,
        cx: float,
        cy: float,
        r: float,
        line_type: str,
        *,
        feature: str | None = None,
        thick: bool = False,
    ) -> None:
        attrs = [
            f'cx="{cx:.3f}"',
            f'cy="{cy:.3f}"',
            f'r="{r:.3f}"',
            'fill="none"',
            'stroke="#111"',
            f'stroke-width="{THICK if thick else THIN}"',
            f'data-line-type="{line_type}"',
        ]
        if feature:
            attrs.append(f'data-feature="{feature}"')
        self.add(f"<circle {' '.join(attrs)} />")
        self.counts[line_type] += 1

    def polygon(self, points: list[tuple[float, float]], line_type: str) -> None:
        pts = " ".join(f"{x:.3f},{y:.3f}" for x, y in points)
        self.add(
            f'<polygon points="{pts}" fill="#111" stroke="none" data-line-type="{line_type}" />'
        )
        self.counts[f"{line_type}-arrow"] += 1

    def text(
        self,
        x: float,
        y: float,
        content: str,
        *,
        size: float = TEXT_H,
        anchor: str = "middle",
        weight: str = "normal",
    ) -> None:
        safe = (
            content.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        self.add(
            f'<text x="{x:.3f}" y="{y:.3f}" font-family="DejaVu Sans, sans-serif" '
            f'font-size="{size:.2f}" font-weight="{weight}" text-anchor="{anchor}" '
            f'fill="#111">{safe}</text>'
        )

    def diameter_symbol(self, x: float, y: float, size: float = TEXT_H) -> float:
        """Draw ⌀ and return the width used."""
        r = size * 0.38
        cx = x + r
        cy = y - size * 0.32
        self.add(
            f'<circle cx="{cx:.3f}" cy="{cy:.3f}" r="{r:.3f}" fill="none" '
            f'stroke="#111" stroke-width="{THIN}" data-line-type="annotation" />'
        )
        self.add(
            f'<line x1="{cx - r * 0.85:.3f}" y1="{cy + r * 0.85:.3f}" '
            f'x2="{cx + r * 0.85:.3f}" y2="{cy - r * 0.85:.3f}" '
            f'stroke="#111" stroke-width="{THIN}" data-line-type="annotation" />'
        )
        return r * 2.0 + 0.6


def hidden_dasharray(length: float) -> str:
    """Fit equal hidden dashes so the line starts and ends on a dash."""
    if length <= HIDDEN_DASH:
        dash = max(length * 0.62, 1.2)
        gap = max(length - dash, 0.6)
        return f"{dash:.2f} {gap:.2f}"
    # n dashes and n-1 gaps.
    n = max(2, int(round((length + HIDDEN_GAP) / (HIDDEN_DASH + HIDDEN_GAP))))
    dash = (length - (n - 1) * HIDDEN_GAP) / n
    if dash < 1.4:
        n = max(2, n - 1)
        dash = (length - (n - 1) * HIDDEN_GAP) / n
    return f"{dash:.2f} {HIDDEN_GAP:.2f}"


def center_dasharray(length: float, anchor: float) -> str | None:
    """Dash pattern with a long dash centered on the feature.

    Returns None when the line is short enough to draw unbroken.
    The drawn pattern starts and ends on a dash.
    """
    if length < 22.0:
        return None

    gap = CENTER_GAP
    short = CENTER_SHORT
    long = min(CENTER_LONG, max(8.0, length * 0.30))
    anchor = min(max(anchor, 0.0), length)

    half = long / 2.0
    center = [max(0.0, anchor - half), min(length, anchor + half)]
    dashes = [center]

    def fill(start: float, end: float, toward_end: bool) -> None:
        """Fill from a center-dash edge out to a line end, finishing on a dash."""
        if toward_end:
            pos = start
            # gap, short, gap, long, ... and force the final dash to the endpoint
            short_next = True
            while end - pos > gap + 2.0:
                pos += gap
                dash_len = short if short_next else long
                dash_end = min(end, pos + dash_len)
                # Leave room for a closing dash when this one would stop short of the end
                # with only a gap left.
                if end - dash_end < gap + 2.0:
                    dash_end = end
                dashes.append([pos, dash_end])
                pos = dash_end
                short_next = not short_next
                if pos >= end - 0.01:
                    return
            dashes[-1][1] = end
        else:
            pos = start
            short_next = True
            while pos - end > gap + 2.0:
                pos -= gap
                dash_len = short if short_next else long
                dash_start = max(end, pos - dash_len)
                if dash_start - end < gap + 2.0:
                    dash_start = end
                dashes.append([dash_start, pos])
                pos = dash_start
                short_next = not short_next
                if pos <= end + 0.01:
                    return
            dashes[-1][0] = end

    fill(center[1], length, True)
    fill(center[0], 0.0, False)
    dashes.sort()

    # Merge dashes that touch, then emit dash/gap lengths from 0 to length.
    merged = [dashes[0][:]]
    for start, stop in dashes[1:]:
        if start <= merged[-1][1] + 0.05:
            merged[-1][1] = max(merged[-1][1], stop)
        else:
            merged.append([start, stop])
    if merged[0][0] > 0.05:
        merged[0][0] = 0.0
    if merged[-1][1] < length - 0.05:
        merged[-1][1] = length

    seq: list[float] = []
    cursor = 0.0
    for start, stop in merged:
        if start > cursor + 0.01:
            seq.append(start - cursor)
        seq.append(stop - start)
        cursor = stop
    # stroke-dasharray must begin with a drawn dash. The first merged dash starts at 0.
    if merged[0][0] > 0.01:
        seq = [0.01] + seq
    return " ".join(f"{v:.2f}" for v in seq)


def arrowhead(tip: tuple[float, float], direction: tuple[float, float]) -> list[tuple[float, float]]:
    """Filled 3:1 arrowhead. direction points from the tail toward the tip."""
    dx, dy = direction
    length = math.hypot(dx, dy) or 1.0
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    base = (tip[0] - ux * ARROW_LEN, tip[1] - uy * ARROW_LEN)
    return [
        tip,
        (base[0] + px * ARROW_WID / 2.0, base[1] + py * ARROW_WID / 2.0),
        (base[0] - px * ARROW_WID / 2.0, base[1] - py * ARROW_WID / 2.0),
    ]


def map_front(px: float, py: float) -> tuple[float, float]:
    # Projector (0, -1, 0): px = -model Z, py = model X.
    # Model X=0 is the left of the front view; model Z=THICKNESS is the top.
    sx = FRONT_LEFT + py * MM
    sy = FRONT_BOTTOM + px * MM
    return sx, sy


def map_top(px: float, py: float) -> tuple[float, float]:
    # Projector (0, 0, 1): px = model X, py = model Y. Front (Y=0) is at the bottom.
    top_bottom = FRONT_BOTTOM - THICKNESS * MM - VIEW_GAP
    sx = FRONT_LEFT + px * MM
    sy = top_bottom - py * MM
    return sx, sy


def map_right(px: float, py: float) -> tuple[float, float]:
    # Projector (1, 0, 0): px = model Z, py = -model Y. Front (Y=0) is on the left.
    right_left = FRONT_LEFT + WIDTH * MM + VIEW_GAP
    sx = right_left + (-py) * MM
    sy = FRONT_BOTTOM - px * MM
    return sx, sy


def front_model(mx: float, mz: float) -> tuple[float, float]:
    return map_front(-mz, mx)


def top_model(mx: float, my: float) -> tuple[float, float]:
    return map_top(mx, my)


def right_model(my: float, mz: float) -> tuple[float, float]:
    return map_right(mz, -my)


def draw_projected_view(sheet: Sheet, view: dict, mapper) -> None:
    for seg in view["visible_segments"]:
        x1, y1 = mapper(seg.x1, seg.y1)
        x2, y2 = mapper(seg.x2, seg.y2)
        sheet.line(x1, y1, x2, y2, "visible", thick=True)
    for circ in view["visible_circles"]:
        cx, cy = mapper(circ.cx, circ.cy)
        sheet.circle(cx, cy, circ.r * MM, "visible", feature="hole", thick=True)
    for seg in view["hidden_segments"]:
        x1, y1 = mapper(seg.x1, seg.y1)
        x2, y2 = mapper(seg.x2, seg.y2)
        length = math.hypot(x2 - x1, y2 - y1)
        sheet.line(x1, y1, x2, y2, "hidden", dash=hidden_dasharray(length))
    for circ in view["hidden_circles"]:
        cx, cy = mapper(circ.cx, circ.cy)
        sheet.circle(cx, cy, circ.r * MM, "hidden", feature="hole")


def draw_center_line(
    sheet: Sheet,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    anchor: tuple[float, float] | None = None,
) -> None:
    length = math.hypot(x2 - x1, y2 - y1)
    if anchor is None:
        anchor_dist = length / 2.0
    else:
        anchor_dist = math.hypot(anchor[0] - x1, anchor[1] - y1)
    pattern = center_dasharray(length, anchor_dist)
    sheet.line(x1, y1, x2, y2, "center", dash=pattern)


def draw_extension(sheet: Sheet, x1: float, y1: float, x2: float, y2: float) -> None:
    sheet.line(x1, y1, x2, y2, "extension")


def draw_dimension(
    sheet: Sheet,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    label: str,
    *,
    text_shift: float = 0.0,
) -> None:
    """Horizontal or vertical dimension with a gap for the measurement.

    Text stays horizontal. On a vertical dimension the text is centered on
    the dimension line, so neighboring dimension lines must leave room for it.
    text_shift moves the label along the dimension when the midpoint would
    land on another line. The text stays between the arrowheads.
    """
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    ux, uy = dx / length, dy / length
    mx = (x1 + x2) / 2.0 + ux * text_shift
    my = (y1 + y2) / 2.0 + uy * text_shift
    vertical = abs(dy) >= abs(dx)
    # Horizontal text needs a gap as wide as the label. Vertical text needs a
    # gap only as tall as the letters.
    gap = (TEXT_H + 2.2) if vertical else max(8.0, len(label) * 2.15)
    gx, gy = ux * gap / 2.0, uy * gap / 2.0
    sheet.line(x1, y1, mx - gx, my - gy, "dimension")
    sheet.line(mx + gx, my + gy, x2, y2, "dimension")
    sheet.polygon(arrowhead((x1, y1), (-ux, -uy)), "dimension")
    sheet.polygon(arrowhead((x2, y2), (ux, uy)), "dimension")
    sheet.text(mx, my + TEXT_H * 0.35, label)


def draw_leader(
    sheet: Sheet,
    tip: tuple[float, float],
    elbow: tuple[float, float],
    land: float,
) -> None:
    sheet.line(tip[0], tip[1], elbow[0], elbow[1], "leader")
    end_x = elbow[0] + land
    sheet.line(elbow[0], elbow[1], end_x, elbow[1], "leader")
    direction = (tip[0] - elbow[0], tip[1] - elbow[1])
    sheet.polygon(arrowhead(tip, direction), "leader")


def draw_border_and_title(sheet: Sheet) -> None:
    x0, y0 = BORDER, BORDER
    x1, y1 = SHEET_W - BORDER, SHEET_H - BORDER
    sheet.line(x0, y0, x1, y0, "border", thick=True)
    sheet.line(x1, y0, x1, y1, "border", thick=True)
    sheet.line(x1, y1, x0, y1, "border", thick=True)
    sheet.line(x0, y1, x0, y0, "border", thick=True)

    tb_w, tb_h = 188.0, 62.0
    tb_x = x1 - tb_w
    tb_y = y1 - tb_h
    # Outer title-block box and internal rules.
    sheet.line(tb_x, tb_y, x1, tb_y, "title-block", thick=True)
    sheet.line(tb_x, tb_y, tb_x, y1, "title-block", thick=True)
    rows = [0.0, 12.0, 24.0, 36.0, 48.0, 62.0]
    for row in rows[1:-1]:
        sheet.line(tb_x, tb_y + row, x1, tb_y + row, "title-block")
    mid = tb_x + 94.0
    sheet.line(mid, tb_y, mid, tb_y + 48.0, "title-block")

    fields = [
        (tb_x + 2.0, tb_y + 4.0, "TITLE", "MOUNTING PLATE"),
        (mid + 2.0, tb_y + 4.0, "MATERIAL", "ASTM A36 STEEL"),
        (tb_x + 2.0, tb_y + 16.0, "DRAWING NO.", "SP-101"),
        (mid + 2.0, tb_y + 16.0, "SCALE", "1:1"),
        (tb_x + 2.0, tb_y + 28.0, "DRAWN BY", "SP"),
        (mid + 2.0, tb_y + 28.0, "DATE", "2026-12-31"),
        (tb_x + 2.0, tb_y + 40.0, "UNITS", "INCHES"),
        (mid + 2.0, tb_y + 40.0, "SHEET", "1 OF 1"),
    ]
    for x, y, label, value in fields:
        sheet.text(x, y, label, size=2.3, anchor="start")
        sheet.text(x, y + 5.6, value, size=3.3, anchor="start", weight="bold")
    sheet.text(tb_x + 2.0, tb_y + 52.2, "TOLERANCES", size=2.3, anchor="start")
    sheet.text(
        tb_x + 2.0,
        tb_y + 58.4,
        "UNLESS OTHERWISE SPECIFIED ±1/16",
        size=3.1,
        anchor="start",
        weight="bold",
    )

    # Third-angle projection symbol, left of the title block.
    draw_projection_symbol(sheet, tb_x - 48.0, tb_y + 18.0)


def draw_projection_symbol(sheet: Sheet, x: float, y: float) -> None:
    """Third-angle symbol: truncated cone on the left, circles on the right.

    ASME Y14.3 / ISO 128 identify third angle by the taper: the small end of
    the cone points toward the concentric circles. The cone is drawn on the
    left here, which is one of the orientations the standard allows.
    """
    # Side view of the frustum. Wide end on the left, small end toward the circles.
    wide = x
    narrow = x + 12.0
    sheet.line(wide, y + 1.6, narrow, y + 4.2, "projection-symbol", thick=True)
    sheet.line(wide, y + 1.6, wide, y + 18.4, "projection-symbol", thick=True)
    sheet.line(wide, y + 18.4, narrow, y + 15.8, "projection-symbol", thick=True)
    sheet.line(narrow, y + 4.2, narrow, y + 15.8, "projection-symbol", thick=True)
    # End view of the frustum, seen from the small end.
    sheet.circle(x + 24.0, y + 10.0, 7.2, "projection-symbol", thick=True)
    sheet.circle(x + 24.0, y + 10.0, 3.6, "projection-symbol", thick=True)
    sheet.line(x + 13.2, y + 10.0, x + 15.6, y + 10.0, "projection-symbol")
    sheet.line(x + 32.4, y + 10.0, x + 35.0, y + 10.0, "projection-symbol")


def annotate(sheet: Sheet) -> None:
    top_bottom = FRONT_BOTTOM - THICKNESS * MM - VIEW_GAP
    top_top = top_bottom - DEPTH * MM
    front_top = FRONT_BOTTOM - THICKNESS * MM
    right_left = FRONT_LEFT + WIDTH * MM + VIEW_GAP
    right_right = right_left + DEPTH * MM

    # --- Center lines in the top view ---
    hole_centers = list(BOLT_HOLES) + [(CENTER_X, CENTER_Y)]
    # Extend the locating center lines out to the dimensions that use them.
    dim_below_1 = top_bottom + DIM_FIRST
    dim_below_2 = dim_below_1 + DIM_STEP
    # Smaller depth dimensions sit closer to the part. The outer line is far
    # enough away that the horizontal "2 1/2" text cannot reach it.
    dim_left_1 = FRONT_LEFT - 14.0
    dim_left_2 = dim_left_1 - 16.0
    dim_right_1 = FRONT_LEFT + WIDTH * MM + DIM_FIRST

    for x, y in hole_centers:
        cx, cy = top_model(x, y)
        radius = (CENTER_DIA / 2.0 if (x, y) == (CENTER_X, CENTER_Y) else BOLT_DIA / 2.0) * MM
        # Horizontal center mark, extended if this hole is used for a location dimension.
        left = cx - radius - CENTER_EXT
        right = cx + radius + CENTER_EXT
        top = cy - radius - CENTER_EXT
        bot = cy + radius + CENTER_EXT
        right_bolt_x = BOLT_EDGE + BOLT_PITCH_X
        back_bolt_y = BOLT_EDGE + BOLT_PITCH_Y
        # Vertical center lines continue down to the width dimension that uses them.
        if _almost(y, BOLT_EDGE) and (_almost(x, BOLT_EDGE) or _almost(x, right_bolt_x)):
            bot = dim_below_1 + EXT_OVER
        if _almost(x, CENTER_X) and _almost(y, CENTER_Y):
            bot = dim_below_2 + EXT_OVER
        # Horizontal center lines continue left to the depth dimension that uses them.
        if _almost(y, BOLT_EDGE) or _almost(y, CENTER_Y):
            left = dim_left_1 - EXT_OVER
        if _almost(x, BOLT_EDGE) and _almost(y, back_bolt_y):
            left = dim_left_1 - EXT_OVER
        if _almost(x, CENTER_X):
            right = dim_right_1 + EXT_OVER
        draw_center_line(sheet, left, cy, right, cy, anchor=(cx, cy))
        draw_center_line(sheet, cx, top, cx, bot, anchor=(cx, cy))

    # Center lines in the front and right views, through each hole column / row.
    front_hole_xs = sorted({BOLT_EDGE, BOLT_EDGE + BOLT_PITCH_X, CENTER_X})
    for x in front_hole_xs:
        sx, sy_mid = front_model(x, THICKNESS / 2.0)
        draw_center_line(
            sheet,
            sx,
            front_top - CENTER_EXT,
            sx,
            FRONT_BOTTOM + CENTER_EXT,
            anchor=(sx, sy_mid),
        )

    right_hole_ys = sorted({BOLT_EDGE, CENTER_Y, BOLT_EDGE + BOLT_PITCH_Y})
    for y in right_hole_ys:
        sx, sy_mid = right_model(y, THICKNESS / 2.0)
        draw_center_line(
            sheet,
            sx,
            front_top - CENTER_EXT,
            sx,
            FRONT_BOTTOM + CENTER_EXT,
            anchor=(sx, sy_mid),
        )

    # --- Top-view dimensions ---
    # Width locations, using extended center lines.
    x_left_hole, _ = top_model(BOLT_EDGE, 0.0)
    x_right_hole, _ = top_model(BOLT_EDGE + BOLT_PITCH_X, 0.0)
    x_center, _ = top_model(CENTER_X, 0.0)
    part_left = FRONT_LEFT
    part_right = FRONT_LEFT + WIDTH * MM

    # 3/4 from the left edge to the first hole column.
    draw_extension(sheet, part_left, top_bottom + EXT_GAP, part_left, dim_below_1 + EXT_OVER)
    draw_dimension(sheet, part_left, dim_below_1, x_left_hole, dim_below_1, "3/4")
    # 4 1/2 between hole columns. The arrows land on the hole center lines.
    draw_dimension(sheet, x_left_hole, dim_below_1, x_right_hole, dim_below_1, "4 1/2")
    # 3 from the left edge to the center hole.
    draw_extension(sheet, part_left, top_bottom + EXT_GAP, part_left, dim_below_2 + EXT_OVER)
    draw_dimension(sheet, part_left, dim_below_2, x_center, dim_below_2, "3")
    # Overall width, farther out.
    dim_below_3 = dim_below_2 + DIM_STEP
    draw_extension(sheet, part_left, top_bottom + EXT_GAP, part_left, dim_below_3 + EXT_OVER)
    draw_extension(sheet, part_right, top_bottom + EXT_GAP, part_right, dim_below_3 + EXT_OVER)
    draw_dimension(sheet, part_left, dim_below_3, part_right, dim_below_3, "6")

    # Depth locations on the left of the top view.
    _, y_front_hole = top_model(0.0, BOLT_EDGE)
    _, y_back_hole = top_model(0.0, BOLT_EDGE + BOLT_PITCH_Y)
    draw_extension(sheet, part_left - EXT_GAP, top_bottom, dim_left_1 - EXT_OVER, top_bottom)
    draw_dimension(sheet, dim_left_1, top_bottom, dim_left_1, y_front_hole, "3/4")
    # The midpoint of this span lies on the center hole's horizontal center
    # line, so the text is shifted toward the back hole and stays clear of it.
    draw_dimension(
        sheet,
        dim_left_1,
        y_front_hole,
        dim_left_1,
        y_back_hole,
        "2 1/2",
        text_shift=8.0,
    )
    draw_extension(sheet, part_left - EXT_GAP, top_top, dim_left_2 - EXT_OVER, top_top)
    draw_extension(sheet, part_left - EXT_GAP, top_bottom, dim_left_2 - EXT_OVER, top_bottom)
    draw_dimension(sheet, dim_left_2, top_top, dim_left_2, top_bottom, "4")

    # Center hole, 2 from the front, on the right of the top view.
    _, y_center = top_model(0.0, CENTER_Y)
    draw_extension(sheet, part_right + EXT_GAP, top_bottom, dim_right_1 + EXT_OVER, top_bottom)
    draw_dimension(sheet, dim_right_1, top_bottom, dim_right_1, y_center, "2")

    # --- Front-view dimensions ---
    dim_front_right = part_right + DIM_FIRST
    draw_extension(sheet, part_right + EXT_GAP, front_top, dim_front_right + EXT_OVER, front_top)
    draw_extension(sheet, part_right + EXT_GAP, FRONT_BOTTOM, dim_front_right + EXT_OVER, FRONT_BOTTOM)
    draw_dimension(sheet, dim_front_right, front_top, dim_front_right, FRONT_BOTTOM, "1")

    # --- Hole callouts on the top view ---
    # Repeated holes: diameter first, then the count in words.
    hx, hy = top_model(BOLT_EDGE + BOLT_PITCH_X, BOLT_EDGE + BOLT_PITCH_Y)
    hole_r = (BOLT_DIA / 2.0) * MM
    angle = math.radians(-35)
    tip = (hx + hole_r * math.cos(angle), hy + hole_r * math.sin(angle))
    elbow = (tip[0] + 18.0, tip[1] - 12.0)
    draw_leader(sheet, tip, elbow, 8.0)
    sym_x = elbow[0] + 10.0
    sheet.diameter_symbol(sym_x, elbow[1] - 1.6)
    sheet.text(sym_x + 5.2, elbow[1] - 1.6, "1/2, 4 HOLES", size=TEXT_H, anchor="start")

    # Center through hole. The note sits in the open area to the right of
    # the top view, and the leader leaves the hole radially.
    cx, cy = top_model(CENTER_X, CENTER_Y)
    hole_r = (CENTER_DIA / 2.0) * MM
    angle2 = math.radians(-28)
    tip2 = (cx + hole_r * math.cos(angle2), cy + hole_r * math.sin(angle2))
    elbow2 = (part_right + 28.0, tip2[1] - 16.0)
    land_end = elbow2[0] + 8.0
    sheet.line(tip2[0], tip2[1], elbow2[0], elbow2[1], "leader")
    sheet.line(elbow2[0], elbow2[1], land_end, elbow2[1], "leader")
    sheet.polygon(arrowhead(tip2, (tip2[0] - elbow2[0], tip2[1] - elbow2[1])), "leader")
    note_x = land_end + 2.0
    note_y = elbow2[1] - 1.4
    sheet.diameter_symbol(note_x, note_y)
    sheet.text(note_x + 5.2, note_y, "1", size=TEXT_H, anchor="start")


# Stable ids for Game 2 identify-line questions. Regenerating the print
# must keep these ids so the question bank can highlight the same lines.
IDENTIFY_LINE_IDS = (
    ('<line x1="68.000" y1="122.600" x2="220.400" y2="122.600"', "mp-visible-top-front"),
    ('<line x1="68.000" y1="194.000" x2="220.400" y2="194.000"', "mp-visible-front-bottom"),
    ('<line x1="93.400" y1="168.600" x2="93.400" y2="194.000"', "mp-hidden-front-bolt"),
    ('<line x1="279.100" y1="194.000" x2="279.100" y2="168.600"', "mp-hidden-side-bolt"),
    ('<line x1="87.050" y1="165.400" x2="87.050" y2="197.200"', "mp-center-front-bolt"),
    ('<line x1="317.200" y1="165.400" x2="317.200" y2="197.200"', "mp-center-side-hole"),
    ('<line x1="220.400" y1="124.100" x2="220.400" y2="153.600"', "mp-ext-width-right"),
    ('<line x1="68.000" y1="150.600" x2="140.200" y2="150.600"', "mp-dim-width-a"),
    ('<line x1="148.200" y1="150.600" x2="220.400" y2="150.600"', "mp-dim-width-b"),
    ('<polygon points="68.000,150.600 71.600,150.000 71.600,151.200"', "mp-dim-width-arrow-l"),
    ('<polygon points="220.400,150.600 216.800,151.200 216.800,150.000"', "mp-dim-width-arrow-r"),
    ('<line x1="66.500" y1="122.600" x2="35.000" y2="122.600"', "mp-ext-height-bottom"),
    ('<line x1="38.000" y1="21.000" x2="38.000" y2="69.000"', "mp-dim-height-a"),
    ('<line x1="38.000" y1="74.600" x2="38.000" y2="122.600"', "mp-dim-height-b"),
    ('<polygon points="38.000,21.000 38.600,24.600 37.400,24.600"', "mp-dim-height-arrow-t"),
    ('<polygon points="38.000,122.600 37.400,119.000 38.600,119.000"', "mp-dim-height-arrow-b"),
    ('<line x1="206.552" y1="36.408" x2="224.552" y2="24.408"', "mp-leader-bolts"),
    ('<line x1="224.552" y1="24.408" x2="232.552" y2="24.408"', "mp-leader-bolts-land"),
    ('<polygon points="206.552,36.408 209.214,33.912 209.880,34.910"', "mp-leader-bolts-arrow"),
    ('<line x1="155.413" y1="65.838" x2="248.400" y2="49.838"', "mp-leader-center"),
    ('<line x1="248.400" y1="49.838" x2="256.400" y2="49.838"', "mp-leader-center-land"),
    ('<polygon points="155.413,65.838 158.860,64.636 159.063,65.819"', "mp-leader-center-arrow"),
)


def stamp_identify_ids(markup: str) -> str:
    for needle, line_id in IDENTIFY_LINE_IDS:
        tagged = needle.replace("<line ", f'<line id="{line_id}" ', 1).replace(
            "<polygon ", f'<polygon id="{line_id}" ', 1
        )
        if needle not in markup:
            raise RuntimeError(f"Could not stamp identify id {line_id}")
        markup = markup.replace(needle, tagged, 1)
    return markup


def write_svg(path: Path, sheet: Sheet) -> None:
    body = stamp_identify_ids("\n    ".join(sheet.parts))
    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{SHEET_W:.1f}mm" height="{SHEET_H:.1f}mm"
     viewBox="0 0 {SHEET_W:.1f} {SHEET_H:.1f}" role="img"
     aria-label="Mounting plate orthographic print">
  <rect x="0" y="0" width="{SHEET_W:.1f}" height="{SHEET_H:.1f}" fill="#ffffff"/>
  <g id="mounting-plate-sheet">
    {body}
  </g>
</svg>
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg, encoding="utf-8")


def main() -> None:
    plate = build_mounting_plate()
    solid = plate.val()
    views = {
        "top": clean_view(project_view(solid, (0.0, 0.0, 1.0))),
        "front": clean_view(project_view(solid, (0.0, -1.0, 0.0))),
        "right": clean_view(project_view(solid, (1.0, 0.0, 0.0))),
    }

    sheet = Sheet()
    sheet.add("<!-- Views projected from one CadQuery solid. -->")
    draw_projected_view(sheet, views["top"], map_top)
    draw_projected_view(sheet, views["front"], map_front)
    draw_projected_view(sheet, views["right"], map_right)
    annotate(sheet)
    draw_border_and_title(sheet)
    write_svg(DRAWING_PATH, sheet)

    print(f"Wrote {DRAWING_PATH}")
    print("Projected geometry:")
    for name, view in views.items():
        print(
            f"  {name}: visible lines {len(view['visible_segments'])}, "
            f"visible circles {len(view['visible_circles'])}, "
            f"hidden lines {len(view['hidden_segments'])}, "
            f"hidden circles {len(view['hidden_circles'])}"
        )
    print("Tagged line counts:")
    for key in sorted(sheet.counts):
        print(f"  {key}: {sheet.counts[key]}")


if __name__ == "__main__":
    main()
