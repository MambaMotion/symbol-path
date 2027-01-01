#!/usr/bin/env python3
"""Model the Symbol Path angle bracket and write its orthographic print.

Rerun from the repository root:

    python3 cad/angle_bracket.py

The script builds one CadQuery solid, projects the top, front, and right-side
views with the CAD kernel hidden-line algorithm, then writes
drawings/angle-bracket.svg.
"""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepLib import BRepLib
from OCP.GeomAbs import GeomAbs_Circle
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS

ROOT = Path(__file__).resolve().parents[1]
DRAWING_PATH = ROOT / "drawings" / "angle-bracket.svg"

# Part sizes, inches. Origin is the front-left-bottom corner.
# X = base leg (left to right), Y = length (front to back), Z = upright (up).
# The upright stands on the left; the base extends to the right.
BASE = 3.0
LENGTH = 3.0
HEIGHT = 3.0
THICKNESS = 0.5
HOLE_DIA = 0.5
HOLE_X = 2.0
HOLE_Z = 2.0
HOLE_Y_FRONT = 0.75
HOLE_Y_BACK = 2.25

BASE_HOLES = (
    (HOLE_X, HOLE_Y_FRONT),
    (HOLE_X, HOLE_Y_BACK),
)
UPRIGHT_HOLES = (
    (HOLE_Y_FRONT, HOLE_Z),
    (HOLE_Y_BACK, HOLE_Z),
)

# Sheet layout. 1 drawing unit = 1 mm. ANSI B landscape, scale 1:1.
SHEET_W = 17.0 * 25.4
SHEET_H = 11.0 * 25.4
MM = 25.4  # millimetres per inch at 1:1
SCALE_LABEL = "1:1"
BORDER = 10.0

# Screen rendering weights. Kept at the ASME 2:1 ratio, raised from the
# 0.3 / 0.6 paper minimums so thin lines stay visible when the ANSI B sheet
# is scaled to a phone. Same values as the Mounting Plate.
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
# Short center marks must be long enough for one long-short-long sequence.
# 12 mm long dashes stay clearly longer than the 6 mm hidden dashes.
CENTER_MARK_LONG = 12.0
CENTER_MARK_LEN = CENTER_MARK_LONG + CENTER_GAP + CENTER_SHORT + CENTER_GAP + CENTER_MARK_LONG

# View placement, SVG coordinates (Y down).
# The right-side view stays left of the title block, and the 3 in. views
# fit above it at 1:1. Dimensions sit beside the views, so the gap is 24.
FRONT_LEFT = 48.0
FRONT_BOTTOM = 197.0
VIEW_GAP = 22.0


def build_angle_bracket() -> cq.Workplane:
    """Return the angle-bracket solid."""
    base = cq.Workplane("XY").box(BASE, LENGTH, THICKNESS, centered=(False, False, False))
    upright = cq.Workplane("XY").box(THICKNESS, LENGTH, HEIGHT, centered=(False, False, False))
    bracket = base.union(upright)
    for x, y in BASE_HOLES:
        cutter = (
            cq.Workplane("XY")
            .transformed(offset=(x, y, -0.05))
            .circle(HOLE_DIA / 2.0)
            .extrude(THICKNESS + 0.1)
        )
        bracket = bracket.cut(cutter)
    for y, z in UPRIGHT_HOLES:
        cutter = (
            cq.Workplane("YZ")
            .transformed(offset=(y, z, -0.05))
            .circle(HOLE_DIA / 2.0)
            .extrude(THICKNESS + 0.1)
        )
        bracket = bracket.cut(cutter)
    return bracket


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
        p0 = curve.Value(curve.FirstParameter())
        p1 = curve.Value(curve.LastParameter())
        if _dist((p0.X(), p0.Y()), (p1.X(), p1.Y())) <= 1.0e-4:
            return Circle2(circle.Location().X(), circle.Location().Y(), circle.Radius())
    points = _sample_edge(edge)
    start, end = points[0], points[-1]
    if _dist(start, end) <= 1.0e-6:
        return None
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
    """Join touching or overlapping pieces that lie on the same line."""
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
    # Merge first so a hidden outline is compared with the full visible edge.
    vis_segs = merge_collinear(vis_segs)
    hid_segs = [s for s in hid_segs if not hidden_lies_on_visible(s, vis_segs)]
    hid_segs = merge_collinear(hid_segs)
    hid_segs = [s for s in hid_segs if not hidden_lies_on_visible(s, vis_segs)]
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
        eid: str | None = None,
    ) -> None:
        attrs = []
        if eid:
            attrs.append(f'id="{eid}"')
        attrs.extend(
            [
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
        )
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

    def polygon(
        self,
        points: list[tuple[float, float]],
        line_type: str,
        *,
        eid: str | None = None,
    ) -> None:
        pts = " ".join(f"{x:.3f},{y:.3f}" for x, y in points)
        id_attr = f'id="{eid}" ' if eid else ""
        self.add(
            f'<polygon {id_attr}points="{pts}" fill="#111" stroke="none" data-line-type="{line_type}" />'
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
    n = max(2, int(round((length + HIDDEN_GAP) / (HIDDEN_DASH + HIDDEN_GAP))))
    dash = (length - (n - 1) * HIDDEN_GAP) / n
    if dash < 1.4:
        n = max(2, n - 1)
        dash = (length - (n - 1) * HIDDEN_GAP) / n
    return f"{dash:.2f} {HIDDEN_GAP:.2f}"


def center_dasharray(length: float, anchors: list[float]) -> str:
    """Long-short-long center line with a short dash on each hole center.

    Hidden lines use even dashes. Center lines use 19 mm long dashes,
    3 mm short dashes, and 1.6 mm gaps, matching the Mounting Plate.
    """
    gap = CENTER_GAP
    short = CENTER_SHORT
    long = CENTER_LONG
    anchors = sorted(min(max(a, short), length - short) for a in anchors) or [length / 2.0]

    # Reserve a short dash on each hole center, with a gap on both sides.
    reserved = []
    for anchor in anchors:
        reserved.append((anchor - short / 2.0, anchor + short / 2.0))

    dashes: list[tuple[float, float]] = list(reserved)

    def paint(start: float, end: float, start_on_dash: bool) -> None:
        if end - start < 4.0:
            if start_on_dash and end - start > 0.8:
                dashes.append((start, end))
            return
        pos = start
        while end - pos >= 4.0:
            dash_end = min(end, pos + long)
            # Leave room for the closing gap before a reserved short dash.
            if end < length - 0.01 and end - dash_end < gap:
                dash_end = end
            if dash_end - pos >= 4.0:
                dashes.append((pos, dash_end))
            pos = dash_end + gap
            if dash_end >= end - 0.01:
                break
        if dashes and start_on_dash:
            pass

    # Each painted span already excludes the gap beside a short dash,
    # and each span starts on a long dash.
    paint(0.0, reserved[0][0] - gap, True)
    for left, right in zip(reserved, reserved[1:]):
        paint(left[1] + gap, right[0] - gap, True)
    paint(reserved[-1][1] + gap, length, True)

    dashes.sort()
    seq: list[float] = []
    cursor = 0.0
    for start, stop in dashes:
        if start > cursor + 0.01:
            seq.append(start - cursor)
        seq.append(stop - start)
        cursor = max(cursor, stop)
    if cursor < length - 0.05:
        # Close on a dash.
        if seq:
            seq[-1] += length - cursor
    if len(seq) < 5:
        raise RuntimeError(f"Center line pattern is not long-short-long: {seq}")
    # Gaps must stay short. A long gap means the pattern was built wrong.
    for index, value in enumerate(seq):
        if index % 2 == 1 and value > 2.2:
            raise RuntimeError(f"Center line gap is too long: {seq}")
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
    sx = FRONT_LEFT + py * MM
    sy = FRONT_BOTTOM + px * MM
    return sx, sy


def map_top(px: float, py: float) -> tuple[float, float]:
    # Projector (0, 0, 1): px = model X, py = model Y. Front (Y=0) is at the bottom.
    top_bottom = FRONT_BOTTOM - HEIGHT * MM - VIEW_GAP
    sx = FRONT_LEFT + px * MM
    sy = top_bottom - py * MM
    return sx, sy


def map_right(px: float, py: float) -> tuple[float, float]:
    # Projector (1, 0, 0): px = model Z, py = -model Y. Front (Y=0) is on the left.
    right_left = FRONT_LEFT + BASE * MM + VIEW_GAP
    sx = right_left + (-py) * MM
    sy = FRONT_BOTTOM - px * MM
    return sx, sy


def front_model(mx: float, mz: float) -> tuple[float, float]:
    return map_front(-mz, mx)


def top_model(mx: float, my: float) -> tuple[float, float]:
    return map_top(mx, my)


def right_model(my: float, mz: float) -> tuple[float, float]:
    return map_right(mz, -my)


def _near_seg(seg: Segment, a: tuple[float, float], b: tuple[float, float], tol: float = 2.0e-3) -> bool:
    return (
        (_dist((seg.x1, seg.y1), a) <= tol and _dist((seg.x2, seg.y2), b) <= tol)
        or (_dist((seg.x1, seg.y1), b) <= tol and _dist((seg.x2, seg.y2), a) <= tol)
    )


def projected_id(view: str, kind: str, seg: Segment) -> str | None:
    """Stable ids for the lines Game 2 identify questions highlight."""
    if view == "top" and kind == "visible" and _near_seg(seg, (0.0, 0.0), (BASE, 0.0)):
        return "ab-visible-top-front"
    if view == "front" and kind == "visible" and _near_seg(seg, (0.0, 0.0), (0.0, BASE)):
        # Front projector stores (-Z, X); the bottom edge is Z=0, X=0 to BASE.
        return "ab-visible-front-bottom"
    if view == "front" and kind == "hidden" and _near_seg(
        seg, (-THICKNESS, HOLE_X - HOLE_DIA / 2.0), (0.0, HOLE_X - HOLE_DIA / 2.0)
    ):
        return "ab-hidden-front-base-hole"
    if view == "top" and kind == "hidden" and _near_seg(
        seg, (0.0, HOLE_Y_FRONT - HOLE_DIA / 2.0), (THICKNESS, HOLE_Y_FRONT - HOLE_DIA / 2.0)
    ):
        return "ab-hidden-top-upright-hole"
    return None


def draw_projected_view(sheet: Sheet, view: dict, mapper, view_name: str) -> None:
    for seg in view["visible_segments"]:
        x1, y1 = mapper(seg.x1, seg.y1)
        x2, y2 = mapper(seg.x2, seg.y2)
        sheet.line(
            x1, y1, x2, y2, "visible", thick=True, eid=projected_id(view_name, "visible", seg)
        )
    for circ in view["visible_circles"]:
        cx, cy = mapper(circ.cx, circ.cy)
        sheet.circle(cx, cy, circ.r * MM, "visible", feature="hole", thick=True)
    for seg in view["hidden_segments"]:
        x1, y1 = mapper(seg.x1, seg.y1)
        x2, y2 = mapper(seg.x2, seg.y2)
        length = math.hypot(x2 - x1, y2 - y1)
        sheet.line(
            x1,
            y1,
            x2,
            y2,
            "hidden",
            dash=hidden_dasharray(length),
            eid=projected_id(view_name, "hidden", seg),
        )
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
    eid: str | None = None,
    anchors: list[tuple[float, float]] | None = None,
) -> None:
    length = math.hypot(x2 - x1, y2 - y1)
    points = anchors if anchors else ([anchor] if anchor else [])
    anchor_dists = [math.hypot(px - x1, py - y1) for px, py in points] or [length / 2.0]
    pattern = center_dasharray(length, anchor_dists)
    sheet.line(x1, y1, x2, y2, "center", dash=pattern, eid=eid)
    if " " not in pattern:
        raise RuntimeError(f"Center line collapsed to a solid stroke: {pattern}")


def draw_extension(
    sheet: Sheet,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    eid: str | None = None,
) -> None:
    sheet.line(x1, y1, x2, y2, "extension", eid=eid)


def draw_dimension(
    sheet: Sheet,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    label: str,
    *,
    text_shift: float = 0.0,
    ids: tuple[str, str, str, str] | None = None,
) -> None:
    """Horizontal or vertical dimension with a gap for the measurement."""
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    ux, uy = dx / length, dy / length
    mx = (x1 + x2) / 2.0 + ux * text_shift
    my = (y1 + y2) / 2.0 + uy * text_shift
    vertical = abs(dy) >= abs(dx)
    gap = (TEXT_H + 2.2) if vertical else max(8.0, len(label) * 2.15)
    gx, gy = ux * gap / 2.0, uy * gap / 2.0
    id_a, id_b, id_l, id_r = ids if ids else (None, None, None, None)
    # Small spans cannot hold two arrowheads and the measurement, so the
    # arrows sit outside and point inward (ASME Y14.5 / textbook Fig. 4-9).
    outside = length < (2.0 * ARROW_LEN + gap + 1.0)
    if outside:
        sheet.line(x1 - ux * 8.0, y1 - uy * 8.0, x1, y1, "dimension", eid=id_a)
        sheet.line(x2, y2, x2 + ux * 8.0, y2 + uy * 8.0, "dimension", eid=id_b)
        sheet.polygon(arrowhead((x1, y1), (ux, uy)), "dimension", eid=id_l)
        sheet.polygon(arrowhead((x2, y2), (-ux, -uy)), "dimension", eid=id_r)
        if vertical:
            # Keep the note on the side toward the part so it does not run
            # into the neighboring view.
            sheet.text(mx - 2.4, my + TEXT_H * 0.35, label, anchor="end")
        else:
            sheet.text(mx, my - 2.2, label)
    else:
        sheet.line(x1, y1, mx - gx, my - gy, "dimension", eid=id_a)
        sheet.line(mx + gx, my + gy, x2, y2, "dimension", eid=id_b)
        sheet.polygon(arrowhead((x1, y1), (-ux, -uy)), "dimension", eid=id_l)
        sheet.polygon(arrowhead((x2, y2), (ux, uy)), "dimension", eid=id_r)
        sheet.text(mx, my + TEXT_H * 0.35, label)


def draw_leader(
    sheet: Sheet,
    tip: tuple[float, float],
    elbow: tuple[float, float],
    land: float,
    ids: tuple[str, str, str] | None = None,
) -> None:
    id_line, id_land, id_arrow = ids if ids else (None, None, None)
    sheet.line(tip[0], tip[1], elbow[0], elbow[1], "leader", eid=id_line)
    end_x = elbow[0] + land
    sheet.line(elbow[0], elbow[1], end_x, elbow[1], "leader", eid=id_land)
    direction = (tip[0] - elbow[0], tip[1] - elbow[1])
    sheet.polygon(arrowhead(tip, direction), "leader", eid=id_arrow)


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
    sheet.line(tb_x, tb_y, x1, tb_y, "title-block", thick=True)
    sheet.line(tb_x, tb_y, tb_x, y1, "title-block", thick=True)
    rows = [0.0, 12.0, 24.0, 36.0, 48.0, 62.0]
    for row in rows[1:-1]:
        sheet.line(tb_x, tb_y + row, x1, tb_y + row, "title-block")
    mid = tb_x + 94.0
    sheet.line(mid, tb_y, mid, tb_y + 48.0, "title-block")

    fields = [
        (tb_x + 2.0, tb_y + 4.0, "TITLE", "ANGLE BRACKET"),
        (mid + 2.0, tb_y + 4.0, "MATERIAL", "ASTM A36 STEEL"),
        (tb_x + 2.0, tb_y + 16.0, "DRAWING NO.", "SP-102"),
        (mid + 2.0, tb_y + 16.0, "SCALE", SCALE_LABEL),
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

    draw_projection_symbol(sheet, tb_x - 48.0, tb_y + 18.0)


def draw_projection_symbol(sheet: Sheet, x: float, y: float) -> None:
    """Third-angle symbol: truncated cone on the left, circles on the right."""
    wide = x
    narrow = x + 12.0
    sheet.line(wide, y + 1.6, narrow, y + 4.2, "projection-symbol", thick=True)
    sheet.line(wide, y + 1.6, wide, y + 18.4, "projection-symbol", thick=True)
    sheet.line(wide, y + 18.4, narrow, y + 15.8, "projection-symbol", thick=True)
    sheet.line(narrow, y + 4.2, narrow, y + 15.8, "projection-symbol", thick=True)
    sheet.circle(x + 24.0, y + 10.0, 7.2, "projection-symbol", thick=True)
    sheet.circle(x + 24.0, y + 10.0, 3.6, "projection-symbol", thick=True)
    sheet.line(x + 13.2, y + 10.0, x + 15.6, y + 10.0, "projection-symbol")
    sheet.line(x + 32.4, y + 10.0, x + 35.0, y + 10.0, "projection-symbol")


def annotate(sheet: Sheet) -> None:
    top_bottom = FRONT_BOTTOM - HEIGHT * MM - VIEW_GAP
    top_top = top_bottom - LENGTH * MM
    front_top = FRONT_BOTTOM - HEIGHT * MM
    right_left = FRONT_LEFT + BASE * MM + VIEW_GAP
    right_right = right_left + LENGTH * MM
    part_left = FRONT_LEFT
    part_right = FRONT_LEFT + BASE * MM
    hole_r = (HOLE_DIA / 2.0) * MM

    dim_left_1 = FRONT_LEFT - 14.0
    dim_top_right_1 = part_right + 14.0
    dim_front_left = FRONT_LEFT - 24.0
    dim_right_1 = right_right + 14.0
    dim_front_hole = FRONT_BOTTOM + DIM_FIRST

    # --- Top view: one center line per hole row and one through the hole column ---
    # The base holes and the upright holes share the same Y locations, so each
    # row gets a single horizontal center line. Those lines stop about 1/8 in
    # past the hole-location dimension. The short dash sits on each hole center.
    upright_left, _ = top_model(0.0, 0.0)
    hole_centers = [top_model(x, y) for x, y in BASE_HOLES]
    for cx, cy in hole_centers:
        # Start far enough left of the hole for a long dash, but do not run
        # back across the length dimension on the left of the top view.
        draw_center_line(
            sheet,
            cx - CENTER_LONG - CENTER_GAP - CENTER_SHORT / 2.0,
            cy,
            dim_top_right_1 + EXT_OVER,
            cy,
            anchor=(cx, cy),
        )
    col_x = hole_centers[0][0]
    draw_center_line(
        sheet,
        col_x,
        hole_centers[1][1] - CENTER_LONG - CENTER_GAP - CENTER_SHORT,
        col_x,
        hole_centers[0][1] + CENTER_LONG + CENTER_GAP + CENTER_SHORT,
        anchors=hole_centers,
        eid="ab-center-top-base-hole",
    )

    # Front-view center lines. The base-hole center line is the end of the
    # 2 in. locating dimension, so it stops about 1/8 in past that dimension.
    sx, sy_mid = front_model(HOLE_X, THICKNESS / 2.0)
    draw_center_line(
        sheet,
        sx,
        sy_mid - CENTER_LONG - CENTER_GAP - CENTER_SHORT / 2.0,
        sx,
        dim_front_hole + EXT_OVER,
        anchor=(sx, sy_mid),
        eid="ab-center-front-base-hole",
    )
    hx0, hy = front_model(0.0, HOLE_Z)
    hx1, _ = front_model(THICKNESS, HOLE_Z)
    hole_mid = (hx0 + hx1) / 2.0
    # The upright holes coincide in this view. The center line still has to
    # show a long-short-long sequence, with the short dash on the hole center.
    mark = CENTER_LONG + CENTER_GAP + CENTER_SHORT / 2.0
    draw_center_line(
        sheet,
        hole_mid - mark,
        hy,
        hole_mid + mark,
        hy,
        anchor=(hole_mid, hy),
    )

    # Right-view center lines. One horizontal line runs through both upright
    # holes and continues to the 2 in. dimension, stopping about 1/8 in past it.
    side_holes = [right_model(y, z) for y, z in UPRIGHT_HOLES]
    mark = CENTER_LONG + CENTER_GAP + CENTER_SHORT / 2.0
    draw_center_line(
        sheet,
        side_holes[0][0] - mark,
        side_holes[0][1],
        dim_right_1 + EXT_OVER,
        side_holes[0][1],
        anchors=side_holes,
    )
    for cx, cy in side_holes:
        draw_center_line(
            sheet,
            cx,
            cy - mark,
            cx,
            cy + mark,
            anchor=(cx, cy),
            eid="ab-center-side-hole" if _almost(cx, side_holes[0][0]) else None,
        )

    # Right-view center lines for the hidden base holes.
    for x, y in BASE_HOLES:
        sx, sy_mid = right_model(y, THICKNESS / 2.0)
        draw_center_line(
            sheet,
            sx,
            sy_mid - mark,
            sx,
            sy_mid + mark,
            anchor=(sx, sy_mid),
        )

    # --- Top-view dimensions ---
    _, y_front_hole = top_model(0.0, HOLE_Y_FRONT)
    _, y_back_hole = top_model(0.0, HOLE_Y_BACK)
    x_hole, _ = top_model(HOLE_X, 0.0)

    draw_extension(sheet, part_left - EXT_GAP, top_top, dim_left_1 - EXT_OVER, top_top)
    draw_extension(sheet, part_left - EXT_GAP, top_bottom, dim_left_1 - EXT_OVER, top_bottom)
    draw_dimension(sheet, dim_left_1, top_top, dim_left_1, top_bottom, "3")

    # Hole locations on the right of the top view, using the extended center lines.
    draw_extension(sheet, part_right + EXT_GAP, top_bottom, dim_top_right_1 + EXT_OVER, top_bottom)
    draw_dimension(sheet, dim_top_right_1, top_bottom, dim_top_right_1, y_front_hole, "3/4")
    draw_dimension(sheet, dim_top_right_1, y_front_hole, dim_top_right_1, y_back_hole, "1 1/2")
    # --- Front-view dimensions ---
    _, z_hole = front_model(0.0, HOLE_Z)
    _, z_step = front_model(0.0, THICKNESS)
    x_hole_front, _ = front_model(HOLE_X, 0.0)
    dim_front_below = dim_front_hole + DIM_STEP
    # Base-hole location from the left edge. The arrow lands on the hole center line.
    draw_extension(sheet, part_left, FRONT_BOTTOM + EXT_GAP, part_left, dim_front_hole + EXT_OVER)
    draw_dimension(sheet, part_left, dim_front_hole, x_hole_front, dim_front_hole, "2")
    draw_extension(
        sheet,
        part_left,
        FRONT_BOTTOM + EXT_GAP,
        part_left,
        dim_front_below + EXT_OVER,
        eid="ab-ext-width-left",
    )
    draw_extension(
        sheet,
        part_right,
        FRONT_BOTTOM + EXT_GAP,
        part_right,
        dim_front_below + EXT_OVER,
        eid="ab-ext-width-right",
    )
    draw_dimension(
        sheet,
        part_left,
        dim_front_below,
        part_right,
        dim_front_below,
        "3",
        ids=("ab-dim-width-a", "ab-dim-width-b", "ab-dim-width-arrow-l", "ab-dim-width-arrow-r"),
    )
    # Overall height on the front view.
    draw_extension(sheet, part_left - EXT_GAP, front_top, dim_front_left - EXT_OVER, front_top)
    draw_extension(sheet, part_left - EXT_GAP, FRONT_BOTTOM, dim_front_left - EXT_OVER, FRONT_BOTTOM)
    draw_dimension(
        sheet,
        dim_front_left,
        front_top,
        dim_front_left,
        FRONT_BOTTOM,
        "3",
        ids=("ab-dim-height-a", "ab-dim-height-b", "ab-dim-height-arrow-t", "ab-dim-height-arrow-b"),
    )

    # Thickness on the front view, in the gap before the right-side view.
    dim_front_right = part_right + 12.0
    draw_extension(sheet, part_right + EXT_GAP, z_step, dim_front_right + EXT_OVER, z_step)
    draw_extension(
        sheet,
        part_right + EXT_GAP,
        FRONT_BOTTOM,
        dim_front_right + EXT_OVER,
        FRONT_BOTTOM,
        eid="ab-ext-thick-bottom",
    )
    draw_dimension(
        sheet,
        dim_front_right,
        z_step,
        dim_front_right,
        FRONT_BOTTOM,
        "1/2",
        ids=("ab-dim-thick-a", "ab-dim-thick-b", "ab-dim-thick-arrow-t", "ab-dim-thick-arrow-b"),
    )

    # Upright thickness, shown once on the front view.
    upright_right = part_left + THICKNESS * MM
    dim_upright = front_top - DIM_FIRST
    draw_extension(sheet, part_left, front_top - EXT_GAP, part_left, dim_upright - EXT_OVER)
    draw_extension(sheet, upright_right, front_top - EXT_GAP, upright_right, dim_upright - EXT_OVER)
    draw_dimension(sheet, part_left, dim_upright, upright_right, dim_upright, "1/2")

    # --- Right-view dimensions ---
    _, z_side_hole = right_model(0.0, HOLE_Z)
    draw_extension(sheet, right_right + EXT_GAP, FRONT_BOTTOM, dim_right_1 + EXT_OVER, FRONT_BOTTOM)
    draw_dimension(sheet, dim_right_1, FRONT_BOTTOM, dim_right_1, z_side_hole, "2")

    # --- Hole callout on the top view ---
    # The leader leaves the back hole radially and the note sits in the open
    # area to the right of the top view, above the hole-location dimensions.
    hx, hy = top_model(HOLE_X, HOLE_Y_BACK)
    angle = math.radians(-40)
    tip = (hx + hole_r * math.cos(angle), hy + hole_r * math.sin(angle))
    elbow = (part_right + 34.0, top_top + 4.0)
    draw_leader(
        sheet,
        tip,
        elbow,
        8.0,
        ids=("ab-leader-holes", "ab-leader-holes-land", "ab-leader-holes-arrow"),
    )
    sym_x = elbow[0] + 10.0
    sheet.diameter_symbol(sym_x, elbow[1] - 1.6)
    sheet.text(sym_x + 5.2, elbow[1] - 1.6, "1/2, 4 HOLES", size=TEXT_H, anchor="start")


def write_svg(path: Path, sheet: Sheet) -> None:
    body = "\n    ".join(sheet.parts)
    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{SHEET_W:.1f}mm" height="{SHEET_H:.1f}mm"
     viewBox="0 0 {SHEET_W:.1f} {SHEET_H:.1f}" role="img"
     aria-label="Angle bracket orthographic print">
  <rect x="0" y="0" width="{SHEET_W:.1f}" height="{SHEET_H:.1f}" fill="#ffffff"/>
  <g id="angle-bracket-sheet">
    {body}
  </g>
</svg>
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg, encoding="utf-8")


def main() -> None:
    bracket = build_angle_bracket()
    solid = bracket.val()
    views = {
        "top": clean_view(project_view(solid, (0.0, 0.0, 1.0))),
        "front": clean_view(project_view(solid, (0.0, -1.0, 0.0))),
        "right": clean_view(project_view(solid, (1.0, 0.0, 0.0))),
    }

    sheet = Sheet()
    sheet.add("<!-- Views projected from one CadQuery solid. -->")
    draw_projected_view(sheet, views["top"], map_top, "top")
    draw_projected_view(sheet, views["front"], map_front, "front")
    draw_projected_view(sheet, views["right"], map_right, "right")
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
        for seg in view["visible_segments"]:
            print(f"    vis {seg}")
        for seg in view["hidden_segments"]:
            print(f"    hid {seg}")
        for circ in view["visible_circles"]:
            print(f"    circ {circ}")
    print("Tagged line counts:")
    for key in sorted(sheet.counts):
        print(f"  {key}: {sheet.counts[key]}")


if __name__ == "__main__":
    main()
