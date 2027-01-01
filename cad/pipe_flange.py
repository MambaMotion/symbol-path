#!/usr/bin/env python3
"""Model the Symbol Path pipe flange and write its orthographic print.

Rerun from the repository root:

    python3 cad/pipe_flange.py

The script builds one CadQuery solid, projects the top and right-side views
with the CAD kernel hidden-line algorithm, cuts a full section for the front
view, then writes drawings/pipe-flange.svg.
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
DRAWING_PATH = ROOT / "drawings" / "pipe-flange.svg"

# Slip-on plate flange, inches. Origin is the flange axis, on the bottom face.
# X = left to right, Y = front to back, Z = thickness (up).
OD = 5.0
THICKNESS = 0.75
BORE = 2.0
BOLT_CIRCLE = 3.5
HOLE_DIA = 0.75
HOLE_ANGLES = (45.0, 135.0, 225.0, 315.0)

# Sheet layout. 1 drawing unit = 1 mm. ANSI B landscape, scale 1:1.
SHEET_W = 17.0 * 25.4
SHEET_H = 11.0 * 25.4
MM = 25.4
SCALE_LABEL = "1:1"
BORDER = 10.0

# Same rendering weights and dash sizes as the approved Angle Bracket.
THIN = 0.5
THICK = 1.0
HIDDEN_DASH = 3.0
HIDDEN_GAP = 1.5
CENTER_LONG = 19.0
CENTER_SHORT = 3.0
CENTER_GAP = 1.6
CUT_DASH = 8.0
CUT_GAP = 1.6
SECTION_GAP = 3.0

EXT_GAP = 1.5
EXT_OVER = 3.0
DIM_FIRST = 12.0
DIM_STEP = 8.0
ARROW_LEN = 3.6
ARROW_WID = 1.2
CUT_ARROW_LEN = 5.4
CUT_ARROW_WID = 1.8
TEXT_H = 3.4
CENTER_OVER = 3.0

# View placement, SVG coordinates (Y down). The right-side view sits above
# the title block so a 5 in. flange can stay at 1:1.
FRONT_LEFT = 78.0
FRONT_BOTTOM = 196.0
VIEW_GAP = 24.0


def hole_centers() -> list[tuple[float, float]]:
    radius = BOLT_CIRCLE / 2.0
    centers = []
    for angle in HOLE_ANGLES:
        rad = math.radians(angle)
        centers.append((radius * math.cos(rad), radius * math.sin(rad)))
    return centers


def build_pipe_flange() -> cq.Workplane:
    """Return the slip-on plate flange solid."""
    flange = cq.Workplane("XY").circle(OD / 2.0).circle(BORE / 2.0).extrude(THICKNESS)
    for x, y in hole_centers():
        cutter = (
            cq.Workplane("XY")
            .transformed(offset=(x, y, -0.05))
            .circle(HOLE_DIA / 2.0)
            .extrude(THICKNESS + 0.1)
        )
        flange = flange.cut(cutter)
    return flange


def build_section_solid(flange: cq.Workplane) -> cq.Workplane:
    """Remove the front half so the front view can show the cut face."""
    cutter = (
        cq.Workplane("XY")
        .transformed(offset=(0.0, -OD / 2.0 - 0.2, -0.1))
        .box(OD + 1.0, OD / 2.0 + 0.2, THICKNESS + 0.2, centered=(True, False, False))
    )
    return flange.cut(cutter)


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
                'stroke="#111"',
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
        dash: str | None = None,
        eid: str | None = None,
    ) -> None:
        attrs = []
        if eid:
            attrs.append(f'id="{eid}"')
        attrs.extend(
            [
                f'cx="{cx:.3f}"',
                f'cy="{cy:.3f}"',
                f'r="{r:.3f}"',
                'fill="none"',
                'stroke="#111"',
                f'stroke-width="{THICK if thick else THIN}"',
                f'data-line-type="{line_type}"',
            ]
        )
        if feature:
            attrs.append(f'data-feature="{feature}"')
        if dash:
            attrs.append(f'stroke-dasharray="{dash}"')
            attrs.append('stroke-linecap="butt"')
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

    def path(
        self,
        d: str,
        line_type: str,
        *,
        eid: str | None = None,
    ) -> None:
        id_attr = f'id="{eid}" ' if eid else ""
        self.add(
            f'<path {id_attr}d="{d}" fill="none" stroke="#111" stroke-width="{THIN}" '
            f'stroke-linecap="butt" data-line-type="{line_type}" />'
        )
        self.counts[line_type] += 1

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
    # Keep the fitted dash near the Angle Bracket hidden-line size.
    while n > 2 and dash < 2.8:
        n -= 1
        dash = (length - (n - 1) * HIDDEN_GAP) / n
    if dash < 1.4:
        n = max(2, n - 1)
        dash = (length - (n - 1) * HIDDEN_GAP) / n
    if length >= 12.0 and n < 3:
        n = 3
        dash = (length - (n - 1) * HIDDEN_GAP) / n
    return f"{dash:.2f} {HIDDEN_GAP:.2f}"


def cutting_dasharray(length: float) -> str:
    """Fit equal cutting-plane dashes so the line starts and ends on a dash."""
    n = max(2, int(round((length + CUT_GAP) / (CUT_DASH + CUT_GAP))))
    dash = (length - (n - 1) * CUT_GAP) / n
    if dash < 3.0:
        n = max(2, n - 1)
        dash = (length - (n - 1) * CUT_GAP) / n
    return f"{dash:.2f} {CUT_GAP:.2f}"


def _dasharray(length: float, dashes: list[tuple[float, float]]) -> str:
    """Turn dash intervals, measured from the line start, into a dash pattern."""
    dashes = sorted(dashes)
    seq: list[float] = []
    cursor = 0.0
    for start, stop in dashes:
        if stop - start < 0.05:
            continue
        if start > cursor + 0.02:
            if not seq:
                seq.append(0.0)
            seq.append(start - cursor)
        seq.append(stop - start)
        cursor = stop
    if cursor < length - 0.05 and seq:
        seq[-1] += length - cursor
    if len(seq) < 5:
        raise RuntimeError(f"Center line pattern is not long-short-long: {seq}")
    for index, value in enumerate(seq):
        if index % 2 == 1 and value > 2.2:
            raise RuntimeError(f"Center line gap is too long: {seq}")
    return " ".join(f"{v:.2f}" for v in seq)


def _assert_center_crossings(
    dashes: list[tuple[float, float]],
    points: list[float],
) -> None:
    ordered = sorted(dashes)
    gaps = [(left[1], right[0]) for left, right in zip(ordered, ordered[1:])]
    for point in points:
        if any(gap_a - 0.05 <= point <= gap_b + 0.05 for gap_a, gap_b in gaps):
            raise RuntimeError(f"Center-line gap lands on {point:.2f}")
        if not any(dash_a - 0.05 <= point <= dash_b + 0.05 for dash_a, dash_b in ordered):
            raise RuntimeError(f"Center line does not cross {point:.2f}")


def hole_center_dashes(
    center: float,
    half_extent: float,
) -> tuple[float, float, list[tuple[float, float]]]:
    """Short dash on the hole center, long dashes across the hole outline."""
    half = CENTER_SHORT / 2.0
    gap = CENTER_GAP
    start = center - half_extent - CENTER_OVER
    end = center + half_extent + CENTER_OVER
    dashes = [
        (start, center - half - gap),
        (center - half, center + half),
        (center + half + gap, end),
    ]
    _assert_center_crossings(dashes, [center - half_extent, center + half_extent])
    for dash_a, dash_b in dashes:
        if dash_b - dash_a > CENTER_LONG + 0.05:
            raise RuntimeError("Hole center dash reads as a solid line")
    return start, end, dashes


def axis_center_dashes(
    start: float,
    end: float,
    protected: list[float],
) -> list[tuple[float, float]]:
    """Long-short-long dashes from start to end, starting and ending on a dash."""
    if end - start < 8.0:
        raise RuntimeError("Axis center line is too short")
    span = end - start
    if span < CENTER_LONG + CENTER_GAP + CENTER_SHORT + CENTER_GAP + 4.0:
        # Short axes, such as the flange thickness, still alternate long and short.
        gap = CENTER_GAP
        short = min(CENTER_SHORT, span * 0.18)
        long_dash = (span - short - 2.0 * gap) / 2.0
        dashes = [
            (start, start + long_dash),
            (start + long_dash + gap, start + long_dash + gap + short),
            (start + long_dash + gap + short + gap, end),
        ]
        _assert_center_crossings(dashes, protected)
        return dashes
    dashes: list[tuple[float, float]] = []
    pos = start
    first_end = min(end, start + CENTER_LONG)
    dashes.append((start, first_end))
    pos = first_end + CENTER_GAP
    if end - pos >= CENTER_SHORT:
        dashes.append((pos, pos + CENTER_SHORT))
        pos = pos + CENTER_SHORT + CENTER_GAP
    while end - pos > CENTER_LONG + CENTER_GAP + CENTER_SHORT + CENTER_GAP + 4.0:
        dashes.append((pos, pos + CENTER_LONG))
        pos = pos + CENTER_LONG + CENTER_GAP
        dashes.append((pos, pos + CENTER_SHORT))
        pos = pos + CENTER_SHORT + CENTER_GAP
    if end - pos < 2.0:
        # Close on the previous dash rather than leaving a stub.
        last_a, _last_b = dashes[-1]
        dashes[-1] = (last_a, end)
    else:
        dashes.append((pos, end))
    _assert_center_crossings(dashes, protected)
    for dash_a, dash_b in dashes:
        if dash_b - dash_a > CENTER_LONG + 6.0:
            raise RuntimeError("Axis center dash reads as a solid line")
    return dashes


def bolt_circle_dasharray(radius: float) -> str:
    """Long-short-long pattern fitted around the bolt-circle circumference."""
    circumference = 2.0 * math.pi * radius
    unit = CENTER_LONG + CENTER_GAP + CENTER_SHORT + CENTER_GAP
    repeats = max(4, int(round(circumference / unit)))
    scale = circumference / (repeats * unit)
    long_dash = CENTER_LONG * scale
    short_dash = CENTER_SHORT * scale
    gap = CENTER_GAP * scale
    parts = []
    for _ in range(repeats):
        parts.extend((long_dash, gap, short_dash, gap))
    return " ".join(f"{value:.2f}" for value in parts)


def arrowhead(
    tip: tuple[float, float],
    direction: tuple[float, float],
    length: float = ARROW_LEN,
    width: float = ARROW_WID,
) -> list[tuple[float, float]]:
    """Filled arrowhead. direction points from the tail toward the tip."""
    dx, dy = direction
    mag = math.hypot(dx, dy) or 1.0
    ux, uy = dx / mag, dy / mag
    px, py = -uy, ux
    base = (tip[0] - ux * length, tip[1] - uy * length)
    return [
        tip,
        (base[0] + px * width / 2.0, base[1] + py * width / 2.0),
        (base[0] - px * width / 2.0, base[1] - py * width / 2.0),
    ]


def top_center() -> tuple[float, float]:
    top_bottom = FRONT_BOTTOM - THICKNESS * MM - VIEW_GAP
    return FRONT_LEFT + (OD / 2.0) * MM, top_bottom - (OD / 2.0) * MM


def map_top(px: float, py: float) -> tuple[float, float]:
    # Projector (0, 0, 1): px = model X, py = model Y. Front (negative Y) is down.
    cx, cy = top_center()
    return cx + px * MM, cy - py * MM


def map_front(px: float, py: float) -> tuple[float, float]:
    # Projector (0, -1, 0): px = -model Z, py = model X.
    sx = FRONT_LEFT + (py + OD / 2.0) * MM
    sy = FRONT_BOTTOM + px * MM
    return sx, sy


def map_right(px: float, py: float) -> tuple[float, float]:
    # Projector (1, 0, 0): px = model Z, py = -model Y. Front is on the left.
    right_left = FRONT_LEFT + OD * MM + VIEW_GAP
    sx = right_left + (py + OD / 2.0) * MM
    sy = FRONT_BOTTOM - px * MM
    return sx, sy


def draw_projected_view(
    sheet: Sheet,
    view: dict,
    mapper,
    *,
    holes: bool,
    hidden: bool = True,
    visible_ids: dict[tuple, str] | None = None,
    hidden_ids: dict[tuple, str] | None = None,
) -> None:
    visible_ids = visible_ids or {}
    hidden_ids = hidden_ids or {}
    for seg in view["visible_segments"]:
        x1, y1 = mapper(seg.x1, seg.y1)
        x2, y2 = mapper(seg.x2, seg.y2)
        sheet.line(
            x1,
            y1,
            x2,
            y2,
            "visible",
            thick=True,
            eid=visible_ids.get(seg.key()),
        )
    for circ in view["visible_circles"]:
        cx, cy = mapper(circ.cx, circ.cy)
        feature = "hole" if holes and circ.r < (OD / 2.0) - 0.05 else None
        sheet.circle(cx, cy, circ.r * MM, "visible", feature=feature, thick=True)
    if not hidden:
        return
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
            eid=hidden_ids.get(seg.key()),
        )
    for circ in view["hidden_circles"]:
        cx, cy = mapper(circ.cx, circ.cy)
        sheet.circle(cx, cy, circ.r * MM, "hidden", feature="hole" if holes else None)


def draw_center_mark(sheet: Sheet, cx: float, cy: float, radius: float, eid: str | None = None) -> None:
    """Small + of short dashes, with long dashes crossing the circle outline."""
    start, end, dashes = hole_center_dashes(0.0, radius)
    pattern = _dasharray(end - start, [(a - start, b - start) for a, b in dashes])
    sheet.line(cx + start, cy, cx + end, cy, "center", dash=pattern, eid=eid)
    sheet.line(cx, cy + start, cx, cy + end, "center", dash=pattern)


def draw_radial_mark(
    sheet: Sheet,
    cx: float,
    cy: float,
    hx: float,
    hy: float,
    hole_r: float,
) -> None:
    """Radial center mark at one bolt hole, broken at the hole-center cross.

    The hole keeps its own short-dash +. The radial line crosses the hole
    outline on both sides and stops about 1/8 in past the outer outline.
    """
    angle = math.atan2(hy - cy, hx - cx)
    ux, uy = math.cos(angle), math.sin(angle)
    hole_dist = math.hypot(hx - cx, hy - cy)
    inner_end = hole_dist - 4.2
    outer_start = hole_dist + 4.2
    inner_start = hole_dist - hole_r - CENTER_OVER
    outer_end = hole_dist + hole_r + CENTER_OVER
    # Inner stub crosses the inner hole outline. Outer stub crosses the outer outline.
    for a, b, outline in (
        (inner_start, inner_end, hole_dist - hole_r),
        (outer_start, outer_end, hole_dist + hole_r),
    ):
        length = b - a
        # A short radial stub still alternates: long dash, gap, short dash.
        dash = max(2.4, length - CENTER_GAP - 2.2)
        short = length - dash - CENTER_GAP
        pattern = f"{dash:.2f} {CENTER_GAP:.2f} {short:.2f}"
        if not (a - 0.05 <= outline <= b + 0.05):
            raise RuntimeError("Radial center mark misses the hole outline")
        sheet.line(
            cx + a * ux,
            cy + a * uy,
            cx + b * ux,
            cy + b * uy,
            "center",
            dash=pattern,
        )


def draw_axis_line(
    sheet: Sheet,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    protected: list[tuple[float, float]],
    eid: str | None = None,
) -> None:
    length = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / length, (y2 - y1) / length
    marks = []
    for px, py in protected:
        along = (px - x1) * ux + (py - y1) * uy
        if -0.05 <= along <= length + 0.05:
            marks.append(along)
    dashes = axis_center_dashes(0.0, length, marks)
    pattern = _dasharray(length, dashes)
    sheet.line(x1, y1, x2, y2, "center", dash=pattern, eid=eid)


def draw_extension(sheet: Sheet, x1: float, y1: float, x2: float, y2: float, eid: str | None = None) -> None:
    sheet.line(x1, y1, x2, y2, "extension", eid=eid)


def draw_dimension(
    sheet: Sheet,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    label: str,
    *,
    diameter: bool = False,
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
    label_w = len(label) * 2.15 + (5.2 if diameter else 0.0)
    gap = (TEXT_H + 2.2 + (4.0 if diameter else 0.0)) if vertical else max(8.0, label_w)
    gx, gy = ux * gap / 2.0, uy * gap / 2.0
    id_a, id_b, id_l, id_r = ids if ids else (None, None, None, None)
    outside = length < (2.0 * ARROW_LEN + gap + 1.0)
    if outside:
        sheet.line(x1 - ux * 8.0, y1 - uy * 8.0, x1, y1, "dimension", eid=id_a)
        sheet.line(x2, y2, x2 + ux * 8.0, y2 + uy * 8.0, "dimension", eid=id_b)
        sheet.polygon(arrowhead((x1, y1), (ux, uy)), "dimension", eid=id_l)
        sheet.polygon(arrowhead((x2, y2), (-ux, -uy)), "dimension", eid=id_r)
        text_y = my + TEXT_H * 0.35
        if vertical:
            text_x = mx + 2.2
            if diameter:
                sheet.diameter_symbol(text_x, text_y)
                sheet.text(text_x + 5.2, text_y, label, anchor="start")
            else:
                sheet.text(text_x, text_y, label, anchor="start")
        else:
            text_y = my - 2.2
            if diameter:
                sheet.diameter_symbol(mx - label_w / 2.0, text_y)
                sheet.text(mx - label_w / 2.0 + 5.2, text_y, label, anchor="start")
            else:
                sheet.text(mx, text_y, label)
    else:
        sheet.line(x1, y1, mx - gx, my - gy, "dimension", eid=id_a)
        sheet.line(mx + gx, my + gy, x2, y2, "dimension", eid=id_b)
        sheet.polygon(arrowhead((x1, y1), (-ux, -uy)), "dimension", eid=id_l)
        sheet.polygon(arrowhead((x2, y2), (ux, uy)), "dimension", eid=id_r)
        text_y = my + TEXT_H * 0.35
        if diameter:
            sheet.diameter_symbol(mx - label_w / 2.0, text_y)
            sheet.text(mx - label_w / 2.0 + 5.2, text_y, label, anchor="start")
        else:
            sheet.text(mx, text_y, label)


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


def draw_cutting_plane(sheet: Sheet, cx: float, cy: float, radius: float) -> None:
    """Thick cutting-plane line across the top view, arrows showing the direction of sight."""
    overhang = 8.0
    turn = 8.0
    left = cx - radius - overhang
    right = cx + radius + overhang
    sheet.line(
        left,
        cy,
        right,
        cy,
        "cutting-plane",
        dash=cutting_dasharray(right - left),
        thick=True,
        eid="pf-cutting-plane",
    )
    # Direction of sight is toward the back of the part, so the section is
    # viewed from the front. In the top view that direction is upward.
    for x, letter_anchor, letter_x in (
        (left, "end", left - 2.2),
        (right, "start", right + 2.2),
    ):
        sheet.line(x, cy, x, cy - turn, "cutting-plane", thick=True)
        tip = (x, cy - turn - CUT_ARROW_LEN)
        sheet.polygon(
            arrowhead(tip, (0.0, -1.0), CUT_ARROW_LEN, CUT_ARROW_WID),
            "cutting-plane",
        )
        sheet.text(letter_x, cy - turn - CUT_ARROW_LEN - 1.2, "A", size=TEXT_H, anchor=letter_anchor, weight="bold")


def _clip_hatch(x1: float, y1: float, x2: float, y2: float, rect: tuple[float, float, float, float]) -> tuple[float, float, float, float] | None:
    """Clip a segment to an axis-aligned rectangle. Returns None if outside."""
    rx0, ry0, rx1, ry1 = rect
    dx, dy = x2 - x1, y2 - y1
    t0, t1 = 0.0, 1.0
    for p, q in (
        (-dx, x1 - rx0),
        (dx, rx1 - x1),
        (-dy, y1 - ry0),
        (dy, ry1 - y1),
    ):
        if abs(p) < 1.0e-9:
            if q < 0.0:
                return None
            continue
        t = q / p
        if p < 0.0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return None
    return (x1 + t0 * dx, y1 + t0 * dy, x1 + t1 * dx, y1 + t1 * dy)


def draw_section_hatch(sheet: Sheet, rects: list[tuple[float, float, float, float]]) -> None:
    """45° section lines, 3 mm apart, on the cut material only."""
    first = True
    for index, rect in enumerate(rects):
        x0, y0, x1, y1 = rect
        inset = 0.35
        clip = (x0 + inset, y0 + inset, x1 - inset, y1 - inset)
        # Lines of slope 1, spaced SECTION_GAP apart perpendicular to the hatch.
        step = SECTION_GAP * math.sqrt(2.0)
        start = math.floor((clip[0] - clip[3]) / step) * step
        stop = clip[2] - clip[1]
        c = start
        while c <= stop + 0.01:
            raw = (clip[0] - 2.0, clip[0] - 2.0 - c, clip[2] + 2.0, clip[2] + 2.0 - c)
            # Parametrize the 45° line y = x - c.
            clipped = _clip_hatch(clip[0] - 4.0, clip[0] - 4.0 - c, clip[2] + 4.0, clip[2] + 4.0 - c, clip)
            if clipped and math.hypot(clipped[2] - clipped[0], clipped[3] - clipped[1]) > 0.8:
                eid = "pf-section-hatch" if first else None
                sheet.line(clipped[0], clipped[1], clipped[2], clipped[3], "section", eid=eid)
                first = False
            c += step
        _ = index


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
        (tb_x + 2.0, tb_y + 4.0, "TITLE", "PIPE FLANGE"),
        (mid + 2.0, tb_y + 4.0, "MATERIAL", "ASTM A36 STEEL"),
        (tb_x + 2.0, tb_y + 16.0, "DRAWING NO.", "SP-103"),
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
    cx, cy = top_center()
    front_top = FRONT_BOTTOM - THICKNESS * MM
    bore_r = (BORE / 2.0) * MM
    # Hatch first so later center lines stay visible on top of the section.
    draw_section_hatch(
        sheet,
        [
            (FRONT_LEFT, front_top, cx - bore_r, FRONT_BOTTOM),
            (cx + bore_r, front_top, FRONT_LEFT + OD * MM, FRONT_BOTTOM),
        ],
    )
    od_r = (OD / 2.0) * MM
    bore_r = (BORE / 2.0) * MM
    bc_r = (BOLT_CIRCLE / 2.0) * MM
    hole_r = (HOLE_DIA / 2.0) * MM
    top_left = cx - od_r
    top_right = cx + od_r
    top_top = cy - od_r
    top_bottom = cy + od_r
    front_top = FRONT_BOTTOM - THICKNESS * MM
    right_left = FRONT_LEFT + OD * MM + VIEW_GAP
    right_right = right_left + OD * MM

    # Bolt circle, then radial center marks and the hole crosses.
    sheet.circle(cx, cy, bc_r, "center", dash=bolt_circle_dasharray(bc_r), eid="pf-center-bolt-circle")

    # Vertical axis of the flange. The horizontal axis is the cutting plane.
    draw_axis_line(
        sheet,
        cx,
        top_top - CENTER_OVER,
        cx,
        top_bottom + CENTER_OVER,
        [(cx, cy - bore_r), (cx, cy + bore_r), (cx, top_top), (cx, top_bottom)],
        eid="pf-center-top-axis",
    )

    for index, (hx, hy) in enumerate(hole_centers()):
        sx, sy = map_top(hx, hy)
        draw_center_mark(
            sheet,
            sx,
            sy,
            hole_r,
            eid="pf-center-hole" if index == 0 else None,
        )
        draw_radial_mark(sheet, cx, cy, sx, sy, hole_r)

    draw_cutting_plane(sheet, cx, cy, od_r)

    # Section center line on the flange axis.
    draw_axis_line(
        sheet,
        cx,
        front_top - CENTER_OVER,
        cx,
        FRONT_BOTTOM + CENTER_OVER,
        [(cx, front_top), (cx, FRONT_BOTTOM)],
        eid="pf-center-section-axis",
    )

    # Right-view center lines: axis, mid-thickness, and the two hole rows.
    right_cx = (right_left + right_right) / 2.0
    mid_z = FRONT_BOTTOM - (THICKNESS / 2.0) * MM
    draw_axis_line(
        sheet,
        right_cx,
        front_top - CENTER_OVER,
        right_cx,
        FRONT_BOTTOM + CENTER_OVER,
        [(right_cx, front_top), (right_cx, FRONT_BOTTOM)],
    )
    draw_axis_line(
        sheet,
        right_left - CENTER_OVER,
        mid_z,
        right_right + CENTER_OVER,
        mid_z,
        [(right_left, mid_z), (right_right, mid_z)],
    )
    hole_ys = sorted({round(y, 4) for _x, y in hole_centers()})
    for hy in hole_ys:
        sx, _ = map_right(0.0, -hy)
        draw_axis_line(
            sheet,
            sx,
            front_top - CENTER_OVER,
            sx,
            FRONT_BOTTOM + CENTER_OVER,
            [(sx, front_top), (sx, FRONT_BOTTOM)],
        )

    # Outside diameter on the left of the top view.
    dim_od = top_left - 16.0
    draw_extension(sheet, top_left - EXT_GAP, top_top, dim_od - EXT_OVER, top_top)
    draw_extension(sheet, top_left - EXT_GAP, top_bottom, dim_od - EXT_OVER, top_bottom)
    draw_dimension(sheet, dim_od, top_top, dim_od, top_bottom, "5", diameter=True)

    # Bolt-circle diameter on the right of the top view. Extension lines
    # start just off the bolt-circle center line, clear of the cutting plane.
    dim_bc = top_right + 34.0
    bc_top = cy - bc_r
    bc_bot = cy + bc_r
    bc_right = cx + bc_r
    draw_extension(sheet, bc_right + EXT_GAP, bc_top, dim_bc + EXT_OVER, bc_top)
    draw_extension(sheet, bc_right + EXT_GAP, bc_bot, dim_bc + EXT_OVER, bc_bot)
    draw_dimension(
        sheet,
        dim_bc,
        bc_top,
        dim_bc,
        bc_bot,
        "3 1/2",
        diameter=True,
        ids=("pf-dim-bc-a", "pf-dim-bc-b", "pf-dim-bc-arrow-t", "pf-dim-bc-arrow-b"),
    )

    # Thickness on the section.
    dim_thk = FRONT_LEFT - 16.0
    draw_extension(sheet, FRONT_LEFT - EXT_GAP, front_top, dim_thk - EXT_OVER, front_top)
    draw_extension(
        sheet,
        FRONT_LEFT - EXT_GAP,
        FRONT_BOTTOM,
        dim_thk - EXT_OVER,
        FRONT_BOTTOM,
        eid="pf-ext-thick-bottom",
    )
    draw_dimension(
        sheet,
        dim_thk,
        front_top,
        dim_thk,
        FRONT_BOTTOM,
        "3/4",
        ids=("pf-dim-thick-a", "pf-dim-thick-b", "pf-dim-thick-arrow-t", "pf-dim-thick-arrow-b"),
    )

    # 45° hole location, measured from the vertical center line down to the
    # lower-right hole so the note stays clear of the top border.
    hole_x, hole_y = hole_centers()[3]
    hsx, hsy = map_top(hole_x, hole_y)
    arc_r = od_r + 10.0
    draw_axis_line(
        sheet,
        cx,
        top_bottom + CENTER_OVER + CENTER_GAP,
        cx,
        cy + arc_r + EXT_OVER,
        [],
    )
    angle = math.atan2(hsy - cy, hsx - cx)
    draw_axis_line(
        sheet,
        cx + (bc_r + hole_r + CENTER_OVER + CENTER_GAP) * math.cos(angle),
        cy + (bc_r + hole_r + CENTER_OVER + CENTER_GAP) * math.sin(angle),
        cx + (arc_r + EXT_OVER) * math.cos(angle),
        cy + (arc_r + EXT_OVER) * math.sin(angle),
        [],
    )
    a0 = math.pi / 2.0
    a1 = angle
    steps = 16
    pts = []
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pts.append((cx + arc_r * math.cos(a), cy + arc_r * math.sin(a)))
    d = "M " + " L ".join(f"{x:.3f} {y:.3f}" for x, y in pts)
    sheet.path(d, "dimension", eid="pf-dim-angle")
    sheet.polygon(arrowhead(pts[0], (pts[0][0] - pts[1][0], pts[0][1] - pts[1][1])), "dimension")
    sheet.polygon(arrowhead(pts[-1], (pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1])), "dimension")
    mid_a = (a0 + a1) / 2.0
    sheet.text(cx + (arc_r + 6.0) * math.cos(mid_a), cy + (arc_r + 6.0) * math.sin(mid_a) + 1.2, "45°")

    # Bore callout. The leader leaves the bottom of the bore, clear of the
    # bolt holes, and the note sits in the open area left of the section.
    bore_tip = (cx, cy + bore_r)
    bore_elbow = (top_left - 4.0, top_bottom + 12.0)
    draw_leader(sheet, bore_tip, bore_elbow, -16.0)
    sheet.diameter_symbol(bore_elbow[0] - 28.0, bore_elbow[1] - 1.6)
    sheet.text(bore_elbow[0] - 22.8, bore_elbow[1] - 1.6, "2", size=TEXT_H, anchor="start")

    # Bolt-hole callout in the open area above and to the right of the top view.
    hx, hy = hole_centers()[0]
    sx, sy = map_top(hx, hy)
    # Keep the note above the bolt-circle dimension extension so no line
    # crosses the callout text. The leader still ends on the upper-right hole.
    elbow = (top_right + 10.0, 40.0)
    tip_ang = math.atan2(elbow[1] - sy, elbow[0] - sx)
    tip = (sx + hole_r * math.cos(tip_ang), sy + hole_r * math.sin(tip_ang))
    draw_leader(
        sheet,
        tip,
        elbow,
        8.0,
        ids=("pf-leader-holes", "pf-leader-holes-land", "pf-leader-holes-arrow"),
    )
    sheet.diameter_symbol(elbow[0] + 10.0, elbow[1] - 1.6)
    sheet.text(elbow[0] + 15.2, elbow[1] - 1.6, "3/4, 4 HOLES", size=TEXT_H, anchor="start")

    sheet.text(cx, FRONT_BOTTOM + 8.0, "SECTION A-A", size=3.6, weight="bold")


def write_svg(path: Path, sheet: Sheet) -> None:
    body = "\n    ".join(sheet.parts)
    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{SHEET_W:.1f}mm" height="{SHEET_H:.1f}mm"
     viewBox="0 0 {SHEET_W:.1f} {SHEET_H:.1f}" role="img"
     aria-label="Pipe flange orthographic print">
  <rect x="0" y="0" width="{SHEET_W:.1f}" height="{SHEET_H:.1f}" fill="#ffffff"/>
  <g id="pipe-flange-sheet">
    {body}
  </g>
</svg>
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg, encoding="utf-8")


def main() -> None:
    flange = build_pipe_flange()
    solid = flange.val()
    section = build_section_solid(flange).val()
    views = {
        "top": clean_view(project_view(solid, (0.0, 0.0, 1.0))),
        "section": clean_view(project_view(section, (0.0, -1.0, 0.0))),
        "right": clean_view(project_view(solid, (1.0, 0.0, 0.0))),
    }

    sheet = Sheet()
    sheet.add("<!-- Views projected from one CadQuery solid. The front view is a full section. -->")
    section_ids = {}
    for seg in views["section"]["visible_segments"]:
        if seg.is_horizontal() and _almost((seg.y1 + seg.y2) / 2.0, -OD / 2.0, 1.0e-3):
            section_ids[seg.key()] = "pf-visible-section-bottom"
            break
    hidden_ids = {}
    for seg in views["right"]["hidden_segments"]:
        if seg.is_horizontal() and _almost(abs((seg.y1 + seg.y2) / 2.0), BORE / 2.0, 1.0e-3):
            hidden_ids[seg.key()] = "pf-hidden-right-bore"
            break
    draw_projected_view(sheet, views["top"], map_top, holes=True)
    draw_projected_view(
        sheet,
        views["section"],
        map_front,
        holes=False,
        hidden=False,
        visible_ids=section_ids,
    )
    draw_projected_view(sheet, views["right"], map_right, holes=True, hidden_ids=hidden_ids)
    annotate(sheet)
    draw_border_and_title(sheet)
    write_svg(DRAWING_PATH, sheet)

    print(f"Wrote {DRAWING_PATH}")
    for name, view in views.items():
        print(
            f"  {name}: visible lines {len(view['visible_segments'])}, "
            f"visible circles {len(view['visible_circles'])}, "
            f"hidden lines {len(view['hidden_segments'])}, "
            f"hidden circles {len(view['hidden_circles'])}"
        )
        for seg in view["visible_segments"]:
            print(f"    vis {seg}")
        for circ in view["visible_circles"]:
            print(f"    circ {circ}")
        for seg in view["hidden_segments"]:
            print(f"    hid {seg}")
    print("Tagged line counts:")
    for key in sorted(sheet.counts):
        print(f"  {key}: {sheet.counts[key]}")


if __name__ == "__main__":
    main()
