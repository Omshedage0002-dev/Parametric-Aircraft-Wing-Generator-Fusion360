# spar_generator.py
from typing import List, Tuple
import adsk.core
import adsk.fusion

import fusion_utils as futils
from wing_geometry import WingGeometryEngine


def _create_rect_sketch(
    comp: adsk.fusion.Component,
    plane: adsk.fusion.ConstructionPlane,
    corners_xz_mm: List[Tuple[float, float]],
    sketch_name: str
) -> adsk.fusion.Sketch:
    """Draw a closed 4-point polygon on an XZ-parallel plane."""
    sketch = comp.sketches.add(plane)
    sketch.name = sketch_name
    sketch.isComputeDeferred = True

    try:
        plane_y_cm = plane.geometry.origin.y
        sketch_pts = []
        for x_mm, z_mm in corners_xz_mm:
            world_pt = adsk.core.Point3D.create(
                futils.mm_to_cm(x_mm),
                plane_y_cm,
                futils.mm_to_cm(z_mm)
            )
            sketch_pts.append(sketch.modelToSketchSpace(world_pt))

        lines = sketch.sketchCurves.sketchLines
        for i in range(len(sketch_pts)):
            p1 = sketch_pts[i]
            p2 = sketch_pts[(i + 1) % len(sketch_pts)]
            lines.addByTwoPoints(p1, p2)
    finally:
        sketch.isComputeDeferred = False

    if sketch.profiles.count == 0:
        raise ValueError(f"Spar sketch '{sketch_name}' failed to form a closed profile.")
    return sketch


def generate_spars(
    right_wing_comp: adsk.fusion.Component,
    engine: WingGeometryEngine
) -> List[adsk.fusion.Component]:
    """
    Generate Front, Rear, and Intermediate spars as separate Fusion 360 components.
    Returns a list of created spar Component objects.
    """
    params = engine.params
    half_span = params.wing.half_span_mm
    root_sec = engine.get_section_at_y(0.0)
    tip_sec = engine.get_section_at_y(half_span)

    spar_defs = engine.get_spar_definitions()
    created_components: List[adsk.fusion.Component] = []

    for spar_name, chord_frac in spar_defs:
        spar_comp = futils.create_component(right_wing_comp, spar_name)
        futils.assign_material(spar_comp, params.spar.material)

        root_plane = futils.create_offset_xz_plane(spar_comp, 0.0, f"{spar_name}_RootPlane")
        tip_plane = futils.create_offset_xz_plane(spar_comp, half_span, f"{spar_name}_TipPlane")

        root_corners = engine.get_spar_rect_at_section(root_sec, chord_frac)
        tip_corners = engine.get_spar_rect_at_section(tip_sec, chord_frac)

        root_sketch = _create_rect_sketch(spar_comp, root_plane, root_corners, f"{spar_name}_RootSketch")
        tip_sketch = _create_rect_sketch(spar_comp, tip_plane, tip_corners, f"{spar_name}_TipSketch")

        loft_feat = futils.create_loft_solid(
            spar_comp,
            [root_sketch.profiles.item(0), tip_sketch.profiles.item(0)],
            feature_name=f"{spar_name}_Loft"
        )
        if loft_feat.bodies.count > 0:
            loft_feat.bodies.item(0).name = spar_name

        created_components.append(spar_comp)

    return created_components