# assembly.py
from datetime import datetime
import os
from typing import Dict, List
import adsk.core
import adsk.fusion

import fusion_utils as futils
from input_parameters import WingProjectParams
from wing_geometry import WingGeometryEngine
import spar_generator
import rib_generator
import skin_generator


def _collect_component_stats(
    root_occ: adsk.fusion.Occurrence
) -> List[Dict[str, str]]:
    """Walk all sub-occurrences and collect component names, body counts, materials, and bounding box sizes."""
    rows: List[Dict[str, str]] = []

    def _walk(occ: adsk.fusion.Occurrence):
        comp = occ.component
        if comp.bRepBodies.count > 0:
            bbox = comp.boundingBox
            dx_mm = (bbox.maxPoint.x - bbox.minPoint.x) * futils.CM_TO_MM
            dy_mm = (bbox.maxPoint.y - bbox.minPoint.y) * futils.CM_TO_MM
            dz_mm = (bbox.maxPoint.z - bbox.minPoint.z) * futils.CM_TO_MM
            mat_name = comp.material.name if comp.material else "Default"
            rows.append({
                "component": comp.name,
                "bodies": str(comp.bRepBodies.count),
                "material": mat_name,
                "dimensions_mm": f"{dx_mm:.1f} x {dy_mm:.1f} x {dz_mm:.1f}",
            })
        for i in range(occ.childOccurrences.count):
            _walk(occ.childOccurrences.item(i))

    _walk(root_occ)
    return rows


def _write_design_report(
    params: WingProjectParams,
    bom_rows: List[Dict[str, str]],
    report_path: str
) -> str:
    """Write a formatted Design Parameter & Component BOM report (.txt)."""
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    w, a, s, r, k = params.wing, params.airfoil, params.spar, params.rib, params.skin

    lines = [
        "================================================================",
        "         PARAMETRIC AIRCRAFT WING - DESIGN & BOM REPORT         ",
        "================================================================",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "--- 1. WING GEOMETRY ---",
        f"Configuration    : {w.configuration}",
        f"Total Wingspan   : {w.total_wingspan_mm:.2f} mm (Half-span: {w.half_span_mm:.2f} mm)",
        f"Root Chord       : {w.root_chord_mm:.2f} mm",
        f"Tip Chord        : {w.tip_chord_mm:.2f} mm",
        f"Sweep Angle      : {w.sweep_angle_deg:.2f} deg",
        f"Dihedral Angle   : {w.dihedral_angle_deg:.2f} deg",
        f"Incidence Angle  : {w.incidence_angle_deg:.2f} deg",
        "",
        "--- 2. AIRFOIL GEOMETRY ---",
        f"Root Airfoil     : {a.root_coord_file or a.root_airfoil} ({a.root_thickness_pct:.1f}% t/c)",
        f"Tip Airfoil      : {a.tip_coord_file or a.tip_airfoil} ({a.tip_thickness_pct:.1f}% t/c)",
        f"Chord Scaling    : {a.chord_scaling:.3f}",
        "",
        "--- 3. SPARS ---",
        f"Count            : {s.num_spars}",
        f"Front / Rear Pos : {s.front_spar_pos_pct:.1f}% / {s.rear_spar_pos_pct:.1f}% chord",
        f"Width x Height   : {s.spar_thickness_mm:.2f} mm x {s.spar_height_mm:.2f} mm",
        f"Material         : {s.material}",
        "",
        "--- 4. RIBS ---",
        f"Distribution     : {'Spacing ' + str(r.rib_spacing_mm) + ' mm' if r.use_spacing else str(r.num_ribs) + ' ribs/side'}",
        f"Rib Thickness    : {r.rib_thickness_mm:.2f} mm",
        f"Spar Cutouts     : {'Yes' if r.spar_cutouts else 'No'}",
        f"Lightening Holes : {'Yes' if r.lightening_holes else 'No'}",
        f"Material         : {r.material}",
        "",
        "--- 5. WING SKIN ---",
        f"Skin Thickness   : {k.skin_thickness_mm:.2f} mm",
        f"Upper / Lower    : {'Yes' if k.generate_upper_skin else 'No'} / {'Yes' if k.generate_lower_skin else 'No'}",
        f"LE / TE Closure  : {'Yes' if k.leading_edge_closure else 'No'} / {'Yes' if k.trailing_edge_closure else 'No'}",
        f"Material         : {k.material}",
        "",
        "--- 6. COMPONENT LIST (RIGHT WING) ---",
        f"{'Component':<28} | {'Bodies':<6} | {'Material':<18} | {'BBox (X x Y x Z mm)'}",
        "-" * 80,
    ]
    for row in bom_rows:
        lines.append(
            f"{row['component']:<28} | {row['bodies']:<6} | {row['material']:<18} | {row['dimensions_mm']}"
        )
    lines.append("================================================================")

    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return report_path


def _mirror_right_wing_to_left(
    assembly_comp: adsk.fusion.Component,
    right_wing_occ: adsk.fusion.Occurrence
) -> adsk.fusion.MirrorFeature:
    """Mirror the entire Right_Wing occurrence across the XZ plane to create Left_Wing."""
    entities = adsk.core.ObjectCollection.create()
    entities.add(right_wing_occ)

    mirrors = assembly_comp.features.mirrorFeatures
    mirror_input = mirrors.createInput(entities, assembly_comp.xZConstructionPlane)
    mirror_feat = mirrors.add(mirror_input)
    mirror_feat.name = "Left_Wing_Mirror"

    # Rename the newly mirrored occurrence if Fusion created one
    if assembly_comp.occurrences.count >= 2:
        left_occ = assembly_comp.occurrences.item(assembly_comp.occurrences.count - 1)
        left_occ.component.name = "Left_Wing"
    return mirror_feat


def build_wing_assembly(params: WingProjectParams) -> Dict[str, str]:
    """
    Master build pipeline:
    1. Validates parameters and initializes WingGeometryEngine.
    2. Creates Aircraft_Wing_Assembly -> Right_Wing (Spars, Ribs, Skins).
    3. Mirrors Right_Wing across XZ plane to create Left_Wing.
    4. Writes Design & BOM Report and exports STEP if requested.
    """
    _, _, design = futils.get_app_and_design()
    root_comp = design.rootComponent

    engine = WingGeometryEngine(params)

    # Create top-level assembly component
    asm_comp = futils.create_component(root_comp, "Aircraft_Wing_Assembly")

    # Create Right_Wing component and keep a reference to its Occurrence
    transform = adsk.core.Matrix3D.create()
    right_occ = asm_comp.occurrences.addNewComponent(transform)
    right_comp = right_occ.component
    right_comp.name = "Right_Wing"

    # Build internal structure and skins on Right_Wing
    spar_generator.generate_spars(right_comp, engine)
    rib_generator.generate_ribs(right_comp, engine)
    skin_generator.generate_skins(right_comp, engine)

    # Mirror Right_Wing -> Left_Wing
    _mirror_right_wing_to_left(asm_comp, right_occ)

    # Collect BOM and write report to Desktop/ParametricWingOutput
    out_dir = os.path.join(os.path.expanduser("~"), "Desktop", "ParametricWingOutput")
    report_path = os.path.join(out_dir, "Wing_Design_Report.txt")
    bom_rows = _collect_component_stats(right_occ)
    _write_design_report(params, bom_rows, report_path)

    result = {"report_path": report_path, "step_path": ""}

    # Optional STEP export
    if params.export_step_path:
        step_file = params.export_step_path
        if not step_file.lower().endswith((".step", ".stp")):
            step_file += ".step"
        result["step_path"] = futils.export_to_step(design, step_file)

    return result