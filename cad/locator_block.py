#!/usr/bin/env python3
"""Model the Symbol Path locator block and write its orthographic print.

Rerun from the repository root:

    python3 cad/locator_block.py

The script builds one CadQuery solid, projects the top, front, and right-side
views with the CAD kernel hidden-line algorithm, then writes
drawings/locator-block.svg.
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
DRAWING_PATH = ROOT / "drawings" / "locator-block.svg"

# Part sizes, inches. Origin is the front-left-bottom corner.
# X = length (left to right), Y = depth (front to back), Z = height (up).
# The low locating step is on the left; the taller pad is on the right.
LENGTH = 4.0
DEPTH = 2.5
HEIGHT = 1.5
LOW_HEIGHT = 0.5
STEP_X = 2.5
MOUNT_DIA = 0.25
MOUNT_X = 0.75
MOUNT_Y_FRONT = 0.5
MOUNT_Y_BACK = 2.0
PIN_DIA = 0.5
PIN_X = 3.25
PIN_Y = 1.25

MOUNT_HOLES = (
    (MOUNT_X, MOUNT_Y_FRONT),
    (MOUNT_X, MOUNT_Y_BACK),
)
PIN_HOLE = (PIN_X, PIN_Y)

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
HIDDEN_DASH = 3.23
HIDDEN_GAP = 1.50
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
CENTER_OVER = 3.0  # 1/8 in past a hole circle, or past a dimension line

# View placement, SVG coordinates (Y down).
# The 4 in. by 2 1/2 in. views fit at 1:1 above the title block.
# Dimensions sit beside the views, so the gap is 36.
FRONT_LEFT = 78.0
FRONT_BOTTOM = 188.0
VIEW_GAP = 36.0


def build_locator_block() -> cq.Workplane:
    """Return the stepped locator-block solid."""
    block = cq.Workplane("XY").box(LENGTH, DEPTH, HEIGHT, centered=(False, False, False))
    step = (
        cq.Workplane("XY")
        .transformed(offset=(-0.05, -0.05, LOW_HEIGHT))
        .box(STEP_X + 0.05, DEPTH + 0.1, HEIGHT - LOW_HEIGHT + 0.1, centered=(False, False, False))
    )
    block = block.cut(step)
    for x, y in MOUNT_HOLES:
        cutter = (
            cq.Workplane("XY")
            .transformed(offset=(x, y, -0.05))
            .circle(MOUNT_DIA / 2.0)
            .extrude(LOW_HEIGHT + 0.1)
        )
        block = block.cut(cutter)
    cutter = (
        cq.Workplane("XY")
        .transformed(offset=(PIN_X, PIN_Y, -0.05))
        .circle(PIN_DIA / 2.0)
        .extrude(HEIGHT + 0.1)
    )
    return block.cut(cutter)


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
    """Fit equal hidden dashes so the line starts and ends on a dash.

    Target dash and gap are 3.23 mm and 1.50 mm. A 1/2 in. line keeps at
    least three dashes.
    """
    half_inch = 0.5 * MM
    if length <= HIDDEN_DASH:
        dash = max(length * 0.62, 1.2)
        gap = max(length - dash, 0.6)
        return f"{dash:.2f} {gap:.2f}"
    n = max(2, int(round((length + HIDDEN_GAP) / (HIDDEN_DASH + HIDDEN_GAP))))
    if length + 0.05 >= half_inch:
        n = max(n, 3)
    dash = (length - (n - 1) * HIDDEN_GAP) / n
    while n > 3 and dash < 2.4:
        n -= 1
        dash = (length - (n - 1) * HIDDEN_GAP) / n
    if dash < 1.4:
        n = max(2, n - 1)
        dash = (length - (n - 1) * HIDDEN_GAP) / n
    if length + 0.05 >= half_inch and n < 3:
        n = 3
        dash = (length - (n - 1) * HIDDEN_GAP) / n
    return f"{dash:.2f} {HIDDEN_GAP:.2f}"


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


def continuous_center_dashes(
    start: float,
    end: float,
    protected: list[float],
) -> list[tuple[float, float]]:
    """Long-short-long dashes from `start` to `end`, starting and ending on a dash.

    Used where a hole center line continues out to a dimension and serves as
    the extension line. Gaps stay off the hole outline, the part outline, and
    the dimension line.
    """
    span = end - start
    if span < 4.0:
        raise RuntimeError("Center-line continuation is too short")
    dashes: list[tuple[float, float]] = []
    pos = start
    first_end = min(end, start + CENTER_LONG)
    if end - first_end < CENTER_GAP + CENTER_SHORT + CENTER_GAP + 4.0:
        dashes.append((start, end))
    else:
        dashes.append((start, first_end))
        pos = first_end + CENTER_GAP
        dashes.append((pos, pos + CENTER_SHORT))
        pos = pos + CENTER_SHORT + CENTER_GAP
        while end - pos > CENTER_LONG + CENTER_GAP + CENTER_SHORT + CENTER_GAP + 4.0:
            dashes.append((pos, pos + CENTER_LONG))
            pos = pos + CENTER_LONG + CENTER_GAP
            dashes.append((pos, pos + CENTER_SHORT))
            pos = pos + CENTER_SHORT + CENTER_GAP
        if end - pos < 2.0:
            raise RuntimeError("Center-line continuation does not close on a dash")
        dashes.append((pos, end))

    gaps = [(left[1], right[0]) for left, right in zip(dashes, dashes[1:])]
    for point in protected:
        if any(gap_a - 0.05 <= point <= gap_b + 0.05 for gap_a, gap_b in gaps):
            raise RuntimeError(f"Center-line gap lands on outline {point:.2f}")
        if not any(dash_a - 0.05 <= point <= dash_b + 0.05 for dash_a, dash_b in dashes):
            raise RuntimeError(f"Center line does not cross outline {point:.2f}")
    return dashes


def hole_center_dashes(
    centers: list[float],
    start: float,
    end: float,
    outlines: list[float],
    close_end: bool = True,
) -> list[tuple[float, float]]:
    """Short dash on each hole center, long dashes across the hole outlines.

    `start` and `end` are the mark limits, about 1/8 in past the outer holes.
    A later extension, when the center line locates a dimension, is added by
    the caller after a gap so this mark still ends just past the hole.
    """
    centers = sorted(centers)
    half = CENTER_SHORT / 2.0
    gap = CENTER_GAP
    dashes: list[tuple[float, float]] = []
    cursor = start
    for center in centers:
        short_a = center - half
        short_b = center + half
        long_end = short_a - gap
        if long_end - cursor < 2.0:
            raise RuntimeError("Center-line long dash is too short to cross the hole")
        dashes.append((cursor, long_end))
        dashes.append((short_a, short_b))
        cursor = short_b + gap
    if close_end:
        if end - cursor < 2.0:
            raise RuntimeError("Center-line closing dash is too short to cross the hole")
        dashes.append((cursor, end))

    # A gap must not land on a hole outline. The long dash has to cross it.
    gaps = []
    ordered = sorted(dashes)
    for left, right in zip(ordered, ordered[1:]):
        gaps.append((left[1], right[0]))
    covered_until = ordered[-1][1]
    for outline in outlines:
        # A continued center line crosses the far outline after this mark.
        if not close_end and outline > covered_until + 0.05:
            continue
        if any(gap_a - 0.05 <= outline <= gap_b + 0.05 for gap_a, gap_b in gaps):
            raise RuntimeError(f"Center-line gap lands on hole outline {outline:.2f}")
        if not any(dash_a - 0.05 <= outline <= dash_b + 0.05 for dash_a, dash_b in ordered):
            raise RuntimeError(f"Center line does not cross hole outline {outline:.2f}")
    return dashes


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
    right_left = FRONT_LEFT + LENGTH * MM + VIEW_GAP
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
    if view == "front" and kind == "visible" and _near_seg(seg, (0.0, 0.0), (0.0, LENGTH)):
        # Front projector stores (-Z, X); the bottom edge is Z=0, X=0 to LENGTH.
        return "lb-visible-front-bottom"
    if view == "front" and kind == "hidden" and _near_seg(
        seg, (-HEIGHT, PIN_X - PIN_DIA / 2.0), (0.0, PIN_X - PIN_DIA / 2.0)
    ):
        return "lb-hidden-front-pin-hole"
    if view == "right" and kind == "hidden" and _near_seg(
        seg, (LOW_HEIGHT, 0.0), (LOW_HEIGHT, -DEPTH)
    ):
        return "lb-hidden-right-step"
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


def _assert_center_crossings(
    dashes: list[tuple[float, float]],
    points: list[float],
) -> None:
    """Require each outline or dimension point to fall on a dash, not in a gap."""
    ordered = sorted(dashes)
    gaps = [(left[1], right[0]) for left, right in zip(ordered, ordered[1:])]
    for point in points:
        on_dash = any(dash_a - 0.05 <= point <= dash_b + 0.05 for dash_a, dash_b in ordered)
        in_gap = any(gap_a + 0.05 < point < gap_b - 0.05 for gap_a, gap_b in gaps)
        if in_gap or not on_dash:
            raise RuntimeError(f"Center-line gap lands on {point:.2f}")


def _fill_center_span(start: float, end: float) -> list[tuple[float, float]]:
    """Long-short-long dashes covering [start, end], starting and ending on a dash."""
    span = end - start
    if span < 2.0:
        raise RuntimeError(f"Center-line span is too short: {span:.2f}")
    if span <= CENTER_LONG + 0.05:
        return [(start, end)]
    dashes: list[tuple[float, float]] = []
    pos = start
    while end - pos > CENTER_LONG + 0.05:
        # Keep a closing dash after this long dash and the following short dash.
        if end - pos < CENTER_LONG + CENTER_GAP + CENTER_SHORT + CENTER_GAP + 2.0:
            long_dash = min(CENTER_LONG, (end - pos - CENTER_GAP - CENTER_SHORT - CENTER_GAP - 2.0))
            if long_dash < 4.0:
                break
            dashes.append((pos, pos + long_dash))
            pos = pos + long_dash + CENTER_GAP
            dashes.append((pos, pos + CENTER_SHORT))
            pos = pos + CENTER_SHORT + CENTER_GAP
            break
        dashes.append((pos, pos + CENTER_LONG))
        pos = pos + CENTER_LONG + CENTER_GAP
        if end - pos > CENTER_SHORT + CENTER_GAP + 2.0:
            dashes.append((pos, pos + CENTER_SHORT))
            pos = pos + CENTER_SHORT + CENTER_GAP
        else:
            break
    if end - pos < 2.0:
        if not dashes:
            return [(start, end)]
        last_a, _last_b = dashes[-1]
        dashes[-1] = (last_a, end)
    else:
        dashes.append((pos, end))
    return dashes


def fitted_center_dashes(
    start: float,
    end: float,
    short_centers: list[float],
    protected: list[float],
) -> list[tuple[float, float]]:
    """Center-line dashes from start to end, with a short dash on each center.

    Long dashes cross every protected outline or dimension point. No dash is
    longer than the Angle Bracket long-dash size, so the line never reads as
    a solid run.
    """
    if end <= start:
        raise RuntimeError("Center-line ends are out of order")
    half = CENTER_SHORT / 2.0
    gap = CENTER_GAP
    shorts = sorted(short_centers)
    dashes: list[tuple[float, float]] = []
    cursor = start
    for center in shorts:
        short_a = center - half
        short_b = center + half
        fill_end = short_a - gap
        if fill_end - cursor < 2.0:
            raise RuntimeError("Center-line long dash is too short before a hole center")
        dashes.extend(_fill_center_span(cursor, fill_end))
        dashes.append((short_a, short_b))
        cursor = short_b + gap
    if end - cursor < 2.0:
        raise RuntimeError("Center-line closing dash is too short")
    dashes.extend(_fill_center_span(cursor, end))
    dashes = _cover_protected_points(dashes, protected)
    for dash_a, dash_b in dashes:
        if dash_b - dash_a > CENTER_LONG + 0.05:
            raise RuntimeError("Center dash reads as a solid line")
    _assert_center_crossings(dashes, protected)
    return dashes


def _cover_protected_points(
    dashes: list[tuple[float, float]],
    protected: list[float],
) -> list[tuple[float, float]]:
    """Nudge dashes so every outline or dimension point sits on a dash."""
    fitted = [list(item) for item in sorted(dashes)]
    for point in sorted(protected):
        if any(dash_a - 0.02 <= point <= dash_b + 0.02 for dash_a, dash_b in fitted):
            continue
        for index in range(len(fitted) - 1):
            left_end = fitted[index][1]
            right_start = fitted[index + 1][0]
            if not (left_end < point < right_start):
                continue
            # Slide the gap past the protected point so a dash crosses it.
            # Keep every dash at least 2.2 mm so a repair cannot leave a stub.
            new_right_start = point - 0.8
            new_left_end = new_right_start - CENTER_GAP
            if (
                new_left_end - fitted[index][0] >= 2.2
                and fitted[index + 1][1] - new_right_start >= 2.2
                and fitted[index + 1][1] - new_right_start <= CENTER_LONG + 0.05
            ):
                fitted[index][1] = new_left_end
                fitted[index + 1][0] = new_right_start
            else:
                new_left_end = point + 0.8
                new_right_start = new_left_end + CENTER_GAP
                fitted[index][1] = new_left_end
                fitted[index + 1][0] = new_right_start
            break
    return [(dash_a, dash_b) for dash_a, dash_b in fitted]


def draw_fitted_center_line(
    sheet: Sheet,
    *,
    horizontal: bool,
    fixed: float,
    start: float,
    end: float,
    short_centers: list[float],
    protected: list[float],
    eid: str | None = None,
) -> None:
    dashes = fitted_center_dashes(start, end, short_centers, protected)
    pattern = _dasharray(end - start, [(a - start, b - start) for a, b in dashes])
    if horizontal:
        sheet.line(start, fixed, end, fixed, "center", dash=pattern, eid=eid)
    else:
        sheet.line(fixed, start, fixed, end, "center", dash=pattern, eid=eid)


def draw_hole_center_line(
    sheet: Sheet,
    *,
    horizontal: bool,
    fixed: float,
    centers: list[float],
    half_extent: float,
    outlines: list[float],
    extend_to: float | None = None,
    continuous_extend: bool = False,
    protected: list[float] | None = None,
    eid: str | None = None,
) -> None:
    """Draw one hole center line, or one line through a row of holes.

    The short dashes sit on the hole centers. Each outer long dash crosses the
    hole outline and ends about 1/8 in past the hole. `extend_to` is used only
    when this center line is also the extension line for a dimension; the line
    then continues and stops about 1/8 in past that dimension line.
    `continuous_extend` keeps the long-short-long center-line pattern running
    from the hole to that stop, with no separate extension segment and no gap
    where an extension line would otherwise start.
    """
    centers = sorted(centers)
    mark_start = centers[0] - half_extent - CENTER_OVER
    mark_end = centers[-1] + half_extent + CENTER_OVER
    line_end = mark_end
    if extend_to is not None and continuous_extend:
        if extend_to < mark_end + 2.0:
            raise RuntimeError("Dimension extension is too short for the center line")
        dashes = hole_center_dashes(
            centers, mark_start, mark_end, outlines, close_end=False
        )
        cont_start = centers[-1] + CENTER_SHORT / 2.0 + CENTER_GAP
        dashes.extend(
            continuous_center_dashes(cont_start, extend_to, protected or outlines)
        )
        line_end = extend_to
    else:
        dashes = hole_center_dashes(centers, mark_start, mark_end, outlines)
        if extend_to is not None:
            if extend_to < mark_end + CENTER_GAP + 2.0:
                raise RuntimeError("Dimension extension is too short for the center line")
            # End the hole mark, leave a gap, then run one dash out to the dimension.
            # That dash crosses the part outline and the dimension line.
            dashes.append((mark_end + CENTER_GAP, extend_to))
            line_end = extend_to
    if horizontal:
        origin = mark_start
        pattern = _dasharray(line_end - origin, [(a - origin, b - origin) for a, b in dashes])
        sheet.line(mark_start, fixed, line_end, fixed, "center", dash=pattern, eid=eid)
    else:
        origin = mark_start
        pattern = _dasharray(line_end - origin, [(a - origin, b - origin) for a, b in dashes])
        sheet.line(fixed, mark_start, fixed, line_end, "center", dash=pattern, eid=eid)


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
    text_offset: float = 2.2,
    ids: tuple[str, str, str, str] | None = None,
) -> None:
    """Horizontal or vertical dimension with a gap for the measurement."""
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    ux, uy = dx / length, dy / length
    mx = (x1 + x2) / 2.0 + ux * text_shift
    my = (y1 + y2) / 2.0 + uy * text_shift
    vertical = abs(dy) >= abs(dx)
    gap = max(TEXT_H + 2.2, len(label) * 2.15) if vertical else max(8.0, len(label) * 2.15)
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
            # Same note placement as the upright 1/2, turned with the
            # dimension: 2.2 mm off the line, on the side away from the part.
            # The text stays horizontal so it reads from the bottom of the sheet.
            sheet.text(mx + text_offset, my + TEXT_H * 0.35, label, anchor="start")
        else:
            sheet.text(mx, my - 2.2, label)
    else:
        sheet.line(x1, y1, mx - gx, my - gy, "dimension", eid=id_a)
        sheet.line(mx + gx, my + gy, x2, y2, "dimension", eid=id_b)
        sheet.polygon(arrowhead((x1, y1), (ux, uy)), "dimension", eid=id_l)
        sheet.polygon(arrowhead((x2, y2), (-ux, -uy)), "dimension", eid=id_r)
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
        (tb_x + 2.0, tb_y + 4.0, "TITLE", "LOCATOR BLOCK"),
        (mid + 2.0, tb_y + 4.0, "MATERIAL", "ASTM A36 STEEL"),
        (tb_x + 2.0, tb_y + 16.0, "DRAWING NO.", "SP-104"),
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
    top_top = top_bottom - DEPTH * MM
    front_top = FRONT_BOTTOM - HEIGHT * MM
    low_top = FRONT_BOTTOM - LOW_HEIGHT * MM
    right_left = FRONT_LEFT + LENGTH * MM + VIEW_GAP
    right_right = right_left + DEPTH * MM
    part_left = FRONT_LEFT
    part_right = FRONT_LEFT + LENGTH * MM
    mount_r = (MOUNT_DIA / 2.0) * MM
    pin_r = (PIN_DIA / 2.0) * MM

    dim_left_1 = FRONT_LEFT - 14.0
    dim_left_2 = dim_left_1 - 16.0
    dim_above_1 = top_top - DIM_FIRST
    dim_above_2 = dim_above_1 - DIM_STEP
    dim_below = top_bottom + DIM_FIRST
    dim_top_right = part_right + 16.0
    dim_top_right_2 = dim_top_right + 16.0
    dim_front_left = FRONT_LEFT - 18.0
    dim_front_right = part_right + 14.0

    mount_cx, y_front_hole = top_model(MOUNT_X, MOUNT_Y_FRONT)
    _, y_back_hole = top_model(MOUNT_X, MOUNT_Y_BACK)
    pin_cx, pin_cy = top_model(PIN_X, PIN_Y)
    step_x, _ = top_model(STEP_X, 0.0)

    # --- Top-view center lines ---
    # Mounting holes share one vertical center line, with a short dash on
    # each hole and a short dash between the circles. That line also locates
    # the 3/4 dimension, so it continues in the center-line pattern and stops
    # about 1/8 in past the dimension.
    mid_mount_y = (y_back_hole + y_front_hole) / 2.0
    mount_start = y_back_hole - mount_r - CENTER_OVER
    mount_end = dim_below + EXT_OVER
    half = CENTER_SHORT / 2.0
    gap = CENTER_GAP
    # Hand-fit this column so the short dashes stay on the hole centers and
    # between the holes, and the 3/4 dimension falls on a dash.
    mount_dashes = [
        (mount_start, y_back_hole - half - gap),
        (y_back_hole - half, y_back_hole + half),
        (y_back_hole + half + gap, mid_mount_y - half - gap),
        (mid_mount_y - half, mid_mount_y + half),
        (mid_mount_y + half + gap, y_front_hole - half - gap),
        (y_front_hole - half, y_front_hole + half),
        (y_front_hole + half + gap, top_bottom + 1.0),
        (top_bottom + 1.0 + gap, mount_end),
    ]
    _assert_center_crossings(
        mount_dashes,
        [
            y_back_hole - mount_r,
            y_back_hole + mount_r,
            y_front_hole - mount_r,
            y_front_hole + mount_r,
            top_bottom,
            dim_below,
        ],
    )
    mount_pattern = _dasharray(
        mount_end - mount_start,
        [(a - mount_start, b - mount_start) for a, b in mount_dashes],
    )
    sheet.line(
        mount_cx,
        mount_start,
        mount_cx,
        mount_end,
        "center",
        dash=mount_pattern,
        eid="lb-center-top-mount-holes",
    )
    # Front mounting-hole row locates the 1/2 dimension on the left.
    draw_fitted_center_line(
        sheet,
        horizontal=True,
        fixed=y_front_hole,
        start=dim_left_2 - EXT_OVER,
        end=mount_cx + mount_r + CENTER_OVER,
        short_centers=[mount_cx],
        protected=[
            mount_cx - mount_r,
            mount_cx + mount_r,
            part_left,
            dim_left_1,
            dim_left_2,
        ],
    )
    draw_fitted_center_line(
        sheet,
        horizontal=True,
        fixed=y_back_hole,
        start=dim_left_2 - EXT_OVER,
        end=mount_cx + mount_r + CENTER_OVER,
        short_centers=[mount_cx],
        protected=[
            mount_cx - mount_r,
            mount_cx + mount_r,
            part_left,
            dim_left_2,
        ],
    )

    # Pin-hole center lines. The horizontal line also marks the depth
    # center of the block and continues to the 3/4 dimension. The vertical
    # line continues to the 1 1/4 dimension.
    draw_fitted_center_line(
        sheet,
        horizontal=True,
        fixed=pin_cy,
        start=part_left - CENTER_OVER,
        end=dim_top_right + EXT_OVER,
        short_centers=[pin_cx],
        protected=[
            part_left,
            step_x,
            pin_cx - pin_r,
            pin_cx + pin_r,
            part_right,
            dim_top_right,
        ],
        eid="lb-center-top-pin-hole",
    )
    draw_fitted_center_line(
        sheet,
        horizontal=False,
        fixed=pin_cx,
        start=dim_above_1 - EXT_OVER,
        end=top_bottom + CENTER_OVER,
        short_centers=[pin_cy],
        protected=[
            dim_above_1,
            top_top,
            pin_cy - pin_r,
            pin_cy + pin_r,
            top_bottom,
        ],
    )

    # Front-view hole axes. These mark the hidden holes and stop past the faces.
    mount_front_x, _ = front_model(MOUNT_X, 0.0)
    pin_front_x, _ = front_model(PIN_X, 0.0)
    draw_fitted_center_line(
        sheet,
        horizontal=False,
        fixed=mount_front_x,
        start=low_top - CENTER_OVER,
        end=FRONT_BOTTOM + CENTER_OVER,
        short_centers=[(low_top + FRONT_BOTTOM) / 2.0],
        protected=[low_top, FRONT_BOTTOM],
    )
    draw_fitted_center_line(
        sheet,
        horizontal=False,
        fixed=pin_front_x,
        start=front_top - CENTER_OVER,
        end=FRONT_BOTTOM + CENTER_OVER,
        short_centers=[(front_top + FRONT_BOTTOM) / 2.0],
        protected=[front_top, FRONT_BOTTOM],
        eid="lb-center-front-pin-hole",
    )

    # Right-view hole axes. Front of the part is on the left of this view.
    for model_y, hole_h, eid in (
        (MOUNT_Y_FRONT, LOW_HEIGHT, None),
        (PIN_Y, HEIGHT, "lb-center-side-pin-hole"),
        (MOUNT_Y_BACK, LOW_HEIGHT, None),
    ):
        sx, _ = right_model(model_y, 0.0)
        face_top = FRONT_BOTTOM - hole_h * MM
        draw_fitted_center_line(
            sheet,
            horizontal=False,
            fixed=sx,
            start=face_top - CENTER_OVER,
            end=FRONT_BOTTOM + CENTER_OVER,
            short_centers=[(face_top + FRONT_BOTTOM) / 2.0],
            protected=[face_top, FRONT_BOTTOM],
            eid=eid,
        )

    # --- Top-view dimensions ---
    # Smaller hole locations sit closer to the part than the overall sizes.
    draw_extension(
        sheet,
        part_left - EXT_GAP,
        top_bottom,
        dim_left_1 - EXT_OVER,
        top_bottom,
    )
    draw_dimension(sheet, dim_left_1, top_bottom, dim_left_1, y_front_hole, "1/2", text_offset=4.5)
    # The 1 1/2 hole spacing uses the two mounting-hole center lines as extensions.
    draw_dimension(sheet, dim_left_2, y_front_hole, dim_left_2, y_back_hole, "1 1/2")
    draw_extension(sheet, part_right + EXT_GAP, top_top, dim_top_right_2 + EXT_OVER, top_top)
    draw_extension(sheet, part_right + EXT_GAP, top_bottom, dim_top_right_2 + EXT_OVER, top_bottom)
    draw_dimension(sheet, dim_top_right_2, top_top, dim_top_right_2, top_bottom, "2 1/2")

    draw_extension(sheet, part_left, top_top - EXT_GAP, part_left, dim_above_1 - EXT_OVER)
    draw_extension(sheet, step_x, top_top - EXT_GAP, step_x, dim_above_1 - EXT_OVER)
    draw_dimension(sheet, part_left, dim_above_1, step_x, dim_above_1, "2 1/2")
    draw_extension(sheet, part_right, top_top - EXT_GAP, part_right, dim_above_1 - EXT_OVER)
    draw_dimension(sheet, pin_cx, dim_above_1, part_right, dim_above_1, "3/4")
    draw_extension(sheet, part_left, top_top - EXT_GAP, part_left, dim_above_2 - EXT_OVER)
    draw_extension(
        sheet,
        part_right,
        top_top - EXT_GAP,
        part_right,
        dim_above_2 - EXT_OVER,
        eid="lb-ext-length-right",
    )
    draw_dimension(
        sheet,
        part_left,
        dim_above_2,
        part_right,
        dim_above_2,
        "4",
        ids=("lb-dim-length-a", "lb-dim-length-b", "lb-dim-length-arrow-l", "lb-dim-length-arrow-r"),
    )

    draw_extension(sheet, part_left, top_bottom + EXT_GAP, part_left, dim_below + EXT_OVER)
    draw_dimension(sheet, part_left, dim_below, mount_cx, dim_below, "3/4")
    draw_extension(
        sheet,
        part_right + EXT_GAP,
        top_bottom,
        dim_top_right + EXT_OVER,
        top_bottom,
    )
    draw_dimension(sheet, dim_top_right, top_bottom, dim_top_right, pin_cy, "1 1/4")

    # --- Front-view dimensions ---
    draw_extension(sheet, part_left - EXT_GAP, front_top, dim_front_left - EXT_OVER, front_top)
    draw_extension(
        sheet,
        part_left - EXT_GAP,
        FRONT_BOTTOM,
        dim_front_left - EXT_OVER,
        FRONT_BOTTOM,
        eid="lb-ext-height-bottom",
    )
    draw_dimension(
        sheet,
        dim_front_left,
        front_top,
        dim_front_left,
        FRONT_BOTTOM,
        "1 1/2",
        ids=("lb-dim-height-a", "lb-dim-height-b", "lb-dim-height-arrow-t", "lb-dim-height-arrow-b"),
    )
    draw_extension(sheet, part_right + EXT_GAP, low_top, dim_front_right + EXT_OVER, low_top)
    draw_extension(sheet, part_right + EXT_GAP, FRONT_BOTTOM, dim_front_right + EXT_OVER, FRONT_BOTTOM)
    draw_dimension(sheet, dim_front_right, low_top, dim_front_right, FRONT_BOTTOM, "1/2")

    # --- Hole callouts on the top view ---
    # Leaders leave the holes radially. The notes sit in the open area to the
    # right of the top view, clear of the hole-location dimensions.
    hx, hy = top_model(MOUNT_X, MOUNT_Y_BACK)
    # Place the mounting-hole note above the left dimensions. The leader
    # approaches the upper-left quadrant of the back hole at an angle, away
    # from its vertical center line and clear of dimension extensions.
    tip = (hx - mount_r / math.sqrt(2.0), hy - mount_r / math.sqrt(2.0))
    elbow = (part_left - 23.0, top_top - 14.4)
    draw_leader(
        sheet,
        tip,
        elbow,
        8.0,
        ids=("lb-leader-holes", "lb-leader-holes-land", "lb-leader-holes-arrow"),
    )
    sheet.diameter_symbol(elbow[0] + 10.0, elbow[1] - 1.6)
    sheet.text(elbow[0] + 15.2, elbow[1] - 1.6, "1/4, 2 HOLES", size=TEXT_H, anchor="start")

    # Route the pin-hole leader above the end of the 1 1/4 dimension so it
    # points to the hole without crossing that dimension line.
    pin_tip = (pin_cx + pin_r, pin_cy)
    pin_elbow = (dim_top_right_2 + 12.0, pin_cy - 20.0)
    draw_leader(sheet, pin_tip, pin_elbow, 8.0)
    sheet.diameter_symbol(pin_elbow[0] + 10.0, pin_elbow[1] - 1.6)
    sheet.text(pin_elbow[0] + 15.2, pin_elbow[1] - 1.6, "1/2", size=TEXT_H, anchor="start")


def write_svg(path: Path, sheet: Sheet) -> None:
    body = "\n    ".join(sheet.parts)
    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{SHEET_W:.1f}mm" height="{SHEET_H:.1f}mm"
     viewBox="0 0 {SHEET_W:.1f} {SHEET_H:.1f}" role="img"
     aria-label="Locator block orthographic print">
  <rect x="0" y="0" width="{SHEET_W:.1f}" height="{SHEET_H:.1f}" fill="#ffffff"/>
  <g id="locator-block-sheet">
    {body}
  </g>
</svg>
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg, encoding="utf-8")


def main() -> None:
    block = build_locator_block()
    solid = block.val()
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
