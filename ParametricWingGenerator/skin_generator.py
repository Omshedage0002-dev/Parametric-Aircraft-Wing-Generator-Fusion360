# skin_generator.py
from typing import Dict, List, Tuple
import adsk.core
import adsk.fusion

import fusion_utils as futils
from wing_geometry import WingGeometryEngine, WingSection


def _create_strip_sketch(
    comp: adsk.fusion.Component,
    plane: adsk.fusion.ConstructionPlane,
    outer_pts_mm: List[Tuple[float, float]],
    inner_pts_mm: List[Tuple[float, float]],
    sketch_name: str
) -> adsk.fusion.Sketch:
    """
    Create a closed strip profile bounded by an outer spline, an inner spline,
    and two straight end-cap lines. Used for upper skin, lower skin, LE, and TE.
    """
    sketch = comp.sketches.add(plane)
    sketch.name = sketch_name
    sketch.isComputeDeferred = True

    try:
        plane_y_cm = plane.geometry.origin.y
        splines = sketch.sketchCurves.sketchFittedSplines
        lines = sketch.sketchCurves.sketchLines

        def _to_collection(pts_mm):
            col = adsk.core.ObjectCollection.create()
            for x_mm, z_mm in pts_mm:
                wpt = adsk.core.Point3D.create(
                    futils.mm_to_cm(x_mm), plane_y_cm, futils.mm_to_cm(z_mm)
                )
                col.add(sketch.modelToSketchSpace(wpt))
            return col

        outer_sp = splines.add(_to_collection(outer_pts_mm))
        if inner_pts_mm:
            inner_sp = splines.add(_to_collection(inner_pts_mm))
            lines.addByTwoPoints(outer_sp.startSketchPoint, inner_sp.startSketchPoint)
            lines.addByTwoPoints(outer_sp.endSketchPoint, inner_sp.endSketchPoint)
        else:
            # Closed wedge (e.g., solid LE or TE closure)
            lines.addByTwoPoints(outer_sp.endSketchPoint, outer_sp.startSketchPoint)
    finally:
        sketch.isComputeDeferred = False

    if sketch.profiles.count == 0:
        raise ValueError(f"Skin sketch '{sketch_name}' did not form a closed profile.")
    return sketch


def _extract_surface_band(
    sec: WingSection,
    x_start: float,
    x_end: float,
    is_upper: bool,
    skin_t_mm: float
) -> Tuple[List[Tuple[float, float]], List[Tuple[float, float]]]:
    """Return (outer_pts_mm, inner_pts_mm) for an upper or lower skin panel between x_start and x_end."""
    offset_norm = skin_t_mm / max(sec.chord_mm, 1e-3)
    outer_pts: List[Tuple[float, float]] = []
    inner_pts: List[Tuple[float, float]] = []

    for x, zu, zl in zip(sec.x_norm, sec.z_upper_norm, sec.z_lower_norm):
        if x_start - 1e-6 <= x <= x_end + 1e-6:
            camber = 0.5 * (zu + zl)
            half_t = 0.5 * (zu - zl)
            inner_half_t = max(half_t - offset_norm, 0.001)
            if is_upper:
                outer_pts.append(sec.transform_point(x, zu))
                inner_pts.append(sec.transform_point(x, camber + inner_half_t))
            else:
                outer_pts.append(sec.transform_point(x, zl))
                inner_pts.append(sec.transform_point(x, camber - inner_half_t))
    return outer_pts, inner_pts


def _extract_nose_or_tail_loop(
    sec: WingSection,
    x_start: float,
    x_end: float
) -> List[Tuple[float, float]]:
    """Return a continuous outer-contour polyline (upper -> lower) for LE or TE solid closure."""
    upper_pts: List[Tuple[float, float]] = []
    lower_pts: List[Tuple[float, float]] = []
    for x, zu, zl in zip(sec.x_norm, sec.z_upper_norm, sec.z_lower_norm):
        if x_start - 1e-6 <= x <= x_end + 1e-6:
            upper_pts.append(sec.transform_point(x, zu))
            lower_pts.append(sec.transform_point(x, zl))

    if x_start <= 0.01:
        # Leading edge: upper (x_end -> 0) + lower (0 -> x_end)
        return list(reversed(upper_pts)) + lower_pts[1:]
    # Trailing edge: upper (x_start -> 1) + lower (1 -> x_start)
    return upper_pts + list(reversed(lower_pts[:-1]))


def generate_skins(
    right_wing_comp: adsk.fusion.Component,
    engine: WingGeometryEngine
) -> Dict[str, adsk.fusion.Component]:
    """
    Generate Upper Skin, Lower Skin, Leading-Edge Structure, and Trailing-Edge Structure
    as separate editable components.
    """
    params = engine.params
    skin_p = params.skin
    half_span = params.wing.half_span_mm
    root_sec = engine.get_section_at_y(0.0)
    tip_sec = engine.get_section_at_y(half_span)

    x_le_end = 0.08 if skin_p.leading_edge_closure else 0.02
    x_te_start = 0.90 if skin_p.trailing_edge_closure else 0.98

    created: Dict[str, adsk.fusion.Component] = {}

    def _build_lofted_part(comp_name: str, root_outer, root_inner, tip_outer, tip_inner):
        comp = futils.create_component(right_wing_comp, comp_name)
        futils.assign_material(comp, skin_p.material)

        r_plane = futils.create_offset_xz_plane(comp, 0.0, f"{comp_name}_RootPlane")
        t_plane = futils.create_offset_xz_plane(comp, half_span, f"{comp_name}_TipPlane")

        r_sk = _create_strip_sketch(comp, r_plane, root_outer, root_inner, f"{comp_name}_RootSketch")
        t_sk = _create_strip_sketch(comp, t_plane, tip_outer, tip_inner, f"{comp_name}_TipSketch")

        loft = futils.create_loft_solid(
            comp,
            [r_sk.profiles.item(0), t_sk.profiles.item(0)],
            feature_name=f"{comp_name}_Loft"
        )
        if loft.bodies.count > 0:
            loft.bodies.item(0).name = comp_name
        created[comp_name] = comp

    # 1. Upper Wing Skin
    if skin_p.generate_upper_skin:
        ro, ri = _extract_surface_band(root_sec, x_le_end, x_te_start, True, skin_p.skin_thickness_mm)
        to, ti = _extract_surface_band(tip_sec, x_le_end, x_te_start, True, skin_p.skin_thickness_mm)
        _build_lofted_part("Upper_Wing_Skin", ro, ri, to, ti)

    # 2. Lower Wing Skin
    if skin_p.generate_lower_skin:
        ro, ri = _extract_surface_band(root_sec, x_le_end, x_te_start, False, skin_p.skin_thickness_mm)
        to, ti = _extract_surface_band(tip_sec, x_le_end, x_te_start, False, skin_p.skin_thickness_mm)
        _build_lofted_part("Lower_Wing_Skin", ro, ri, to, ti)

    # 3. Leading-Edge Structure
    if skin_p.leading_edge_closure:
        ro = _extract_nose_or_tail_loop(root_sec, 0.0, x_le_end)
        to = _extract_nose_or_tail_loop(tip_sec, 0.0, x_le_end)
        _build_lofted_part("Leading_Edge_Structure", ro, [], to, [])

    # 4. Trailing-Edge Structure
    if skin_p.trailing_edge_closure:
        ro = _extract_nose_or_tail_loop(root_sec, x_te_start, 1.0)
        to = _extract_nose_or_tail_loop(tip_sec, x_te_start, 1.0)
        _build_lofted_part("Trailing_Edge_Structure", ro, [], to, [])

    return created