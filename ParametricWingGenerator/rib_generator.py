# rib_generator.py
import adsk.core
import adsk.fusion

import fusion_utils as futils
from wing_geometry import WingGeometryEngine


def _add_rect_to_sketch(
    sketch: adsk.fusion.Sketch,
    plane_y_cm: float,
    corners_xz_mm: list
) -> None:
    """Add a closed rectangle (e.g., spar cutout) to an existing sketch."""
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
        lines.addByTwoPoints(sketch_pts[i], sketch_pts[(i + 1) % len(sketch_pts)])


def _select_largest_profile(sketch: adsk.fusion.Sketch) -> adsk.fusion.Profile:
    """
    Select the main rib web profile (largest area), automatically excluding
    spar cutout rectangles and lightening hole circles.
    """
    best_profile = None
    max_area = -1.0
    for i in range(sketch.profiles.count):
        prof = sketch.profiles.item(i)
        area = prof.areaProperties().area
        if area > max_area:
            max_area = area
            best_profile = prof
    if best_profile is None:
        raise ValueError(f"No valid profile found in rib sketch '{sketch.name}'.")
    return best_profile


def generate_ribs(
    right_wing_comp: adsk.fusion.Component,
    engine: WingGeometryEngine
) -> adsk.fusion.Component:
    """
    Generate all spanwise ribs inside a 'Wing_Ribs' component with optional
    spar cutouts and lightening holes.
    """
    params = engine.params
    rib_comp = futils.create_component(right_wing_comp, "Wing_Ribs")
    futils.assign_material(rib_comp, params.rib.material)

    y_positions = engine.get_rib_y_positions()
    spar_defs = engine.get_spar_definitions()
    skin_t = params.skin.skin_thickness_mm
    # Fusion symmetric extrude takes HALF the total thickness
    half_rib_t = params.rib.rib_thickness_mm / 2.0

    for idx, y_mm in enumerate(y_positions, start=1):
        sec = engine.get_section_at_y(y_mm)
        plane = futils.create_offset_xz_plane(rib_comp, y_mm, f"Rib_{idx:02d}_Plane")

        # 1. Outer rib boundary (inset by skin thickness so ribs sit inside the skin)
        inner_loop = sec.get_inner_loop_mm(skin_t)
        sketch = futils.create_closed_airfoil_sketch(
            rib_comp, plane, inner_loop, sketch_name=f"Rib_{idx:02d}_Sketch"
        )

        sketch.isComputeDeferred = True
        try:
            plane_y_cm = plane.geometry.origin.y

            # 2. Spar attachment cutouts
            if params.rib.spar_cutouts:
                for _, chord_frac in spar_defs:
                    corners = engine.get_spar_rect_at_section(sec, chord_frac)
                    _add_rect_to_sketch(sketch, plane_y_cm, corners)

            # 3. Optional lightening holes between adjacent spars
            if params.rib.lightening_holes and len(spar_defs) >= 2:
                circles = sketch.sketchCurves.sketchCircles
                for i in range(len(spar_defs) - 1):
                    c1 = spar_defs[i][1]
                    c2 = spar_defs[i + 1][1]
                    mid_frac = 0.5 * (c1 + c2)
                    zu, zl = sec.eval_local_z_norm(mid_frac)
                    local_h_mm = (zu - zl) * sec.chord_mm - 2.0 * skin_t
                    bay_w_mm = (c2 - c1) * sec.chord_mm - params.spar.spar_thickness_mm

                    # Keep a safe structural margin around the hole
                    radius_mm = min(local_h_mm * 0.28, bay_w_mm * 0.25)
                    if radius_mm >= 3.0:
                        cx_mm, cz_mm = sec.transform_point(mid_frac, 0.5 * (zu + zl))
                        world_center = adsk.core.Point3D.create(
                            futils.mm_to_cm(cx_mm),
                            plane_y_cm,
                            futils.mm_to_cm(cz_mm)
                        )
                        sketch_center = sketch.modelToSketchSpace(world_center)
                        circles.addByCenterRadius(sketch_center, futils.mm_to_cm(radius_mm))
        finally:
            sketch.isComputeDeferred = False

        # 4. Extrude the main rib web symmetrically
        web_profile = _select_largest_profile(sketch)
        ext_feat = futils.create_extrude_solid(
            rib_comp,
            web_profile,
            distance_mm=half_rib_t,
            symmetric=True,
            feature_name=f"Rib_{idx:02d}_Extrude"
        )
        if ext_feat.bodies.count > 0:
            ext_feat.bodies.item(0).name = f"Rib_{idx:02d}"

    return rib_comp