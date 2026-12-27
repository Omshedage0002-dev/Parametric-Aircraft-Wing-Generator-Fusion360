# fusion_utils.py
import math
import os
import traceback
import adsk.core
import adsk.fusion

MM_TO_CM = 0.1
CM_TO_MM = 10.0


def mm_to_cm(value_mm: float) -> float:
    """Convert millimeters to Fusion 360 internal units (centimeters)."""
    return float(value_mm) * MM_TO_CM


def deg_to_rad(angle_deg: float) -> float:
    """Convert degrees to radians."""
    return math.radians(float(angle_deg))


def get_app_and_design():
    """Return active Fusion 360 Application, UserInterface, and Design."""
    app = adsk.core.Application.get()
    ui = app.userInterface
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        raise RuntimeError("No active Fusion 360 Design found. Open a design document first.")
    # Ensure parametric (timeline) modeling mode is active
    if design.designType != adsk.fusion.DesignTypes.ParametricDesignType:
        design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    return app, ui, design


def create_component(parent_comp: adsk.fusion.Component, name: str) -> adsk.fusion.Component:
    """Create a new sub-component under parent_comp at the origin."""
    transform = adsk.core.Matrix3D.create()
    occurrence = parent_comp.occurrences.addNewComponent(transform)
    comp = occurrence.component
    comp.name = name
    return comp


def create_offset_xz_plane(
    comp: adsk.fusion.Component,
    offset_y_mm: float,
    plane_name: str = ""
) -> adsk.fusion.ConstructionPlane:
    """
    Create a construction plane offset from the XZ plane along the Y-axis (spanwise).
    """
    planes = comp.constructionPlanes
    plane_input = planes.createInput()
    offset_val = adsk.core.ValueInput.createByReal(mm_to_cm(offset_y_mm))
    plane_input.setByOffset(comp.xZConstructionPlane, offset_val)
    plane = planes.add(plane_input)
    if plane_name:
        plane.name = plane_name
    return plane


def create_closed_airfoil_sketch(
    comp: adsk.fusion.Component,
    plane: adsk.fusion.ConstructionPlane,
    points_xz_mm: list,
    sketch_name: str = "AirfoilSketch"
) -> adsk.fusion.Sketch:
    """
    Create a closed airfoil sketch on an XZ-parallel construction plane.
    points_xz_mm: List of (x_mm, z_mm) tuples ordered from TE -> Upper -> LE -> Lower -> TE.
    Note: On an XZ-offset plane, Sketch X = World X, Sketch Y = World Z (or -Z depending on normal).
    We use sketch.modelToSketchSpace() to guarantee exact 3D world alignment.
    """
    sketch = comp.sketches.add(plane)
    sketch.name = sketch_name
    sketch.isComputeDeferred = True

    try:
        # Determine the Y coordinate of this plane in world space
        plane_origin_y = plane.geometry.origin.y  # in cm

        pts_collection = adsk.core.ObjectCollection.create()
        for x_mm, z_mm in points_xz_mm:
            world_pt = adsk.core.Point3D.create(
                mm_to_cm(x_mm),
                plane_origin_y,
                mm_to_cm(z_mm)
            )
            sketch_pt = sketch.modelToSketchSpace(world_pt)
            pts_collection.add(sketch_pt)

        # Create fitted spline through airfoil coordinates
        spline = sketch.sketchCurves.sketchFittedSplines.add(pts_collection)

        # Close trailing edge if start and end points are not coincident
        first_pt = spline.startSketchPoint
        last_pt = spline.endSketchPoint
        if first_pt.geometry.distanceTo(last_pt.geometry) > 1e-5:
            sketch.sketchCurves.sketchLines.addByTwoPoints(last_pt, first_pt)
    finally:
        sketch.isComputeDeferred = False

    if sketch.profiles.count == 0:
        raise ValueError(f"Sketch '{sketch_name}' did not form a closed profile. Check airfoil coordinates.")

    return sketch


def create_loft_solid(
    comp: adsk.fusion.Component,
    profiles: list,
    operation=adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
    feature_name: str = "WingLoft"
) -> adsk.fusion.LoftFeature:
    """Create a solid loft across a list of adsk.fusion.Profile objects."""
    loft_feats = comp.features.loftFeatures
    loft_input = loft_feats.createInput(operation)
    for prof in profiles:
        loft_input.loftSections.add(prof)
    loft_input.isSolid = True
    loft_input.isClosed = False
    loft_feat = loft_feats.add(loft_input)
    loft_feat.name = feature_name
    return loft_feat


def create_extrude_solid(
    comp: adsk.fusion.Component,
    profile: adsk.fusion.Profile,
    distance_mm: float,
    symmetric: bool = True,
    operation=adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
    feature_name: str = "ExtrudeFeature"
) -> adsk.fusion.ExtrudeFeature:
    """Extrude a sketch profile into a solid body."""
    extrudes = comp.features.extrudeFeatures
    ext_input = extrudes.createInput(profile, operation)
    dist_val = adsk.core.ValueInput.createByReal(mm_to_cm(distance_mm))
    ext_input.setDistanceExtent(symmetric, dist_val)
    ext_feat = extrudes.add(ext_input)
    ext_feat.name = feature_name
    return ext_feat


def assign_material(comp: adsk.fusion.Component, material_name: str) -> bool:
    """
    Search Fusion 360 material libraries and assign a material to a component.
    Returns True if assigned, False if material_name was not found.
    """
    app = adsk.core.Application.get()
    for lib in app.materialLibraries:
        mat = lib.materials.itemByName(material_name)
        if mat:
            comp.material = mat
            return True
    return False


def export_to_step(design: adsk.fusion.Design, filepath: str) -> str:
    """Export the active root component to a STEP (.step) file."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    export_mgr = design.exportManager
    step_options = export_mgr.createSTEPExportOptions(filepath, design.rootComponent)
    success = export_mgr.execute(step_options)
    if not success:
        raise RuntimeError(f"Failed to export STEP file to {filepath}")
    return filepath


def show_error(ui: adsk.core.UserInterface, title: str, exc: Exception):
    """Display a formatted error dialog with traceback in Fusion 360."""
    if ui:
        ui.messageBox(f"{str(exc)}\n\n{traceback.format_exc()}", title)