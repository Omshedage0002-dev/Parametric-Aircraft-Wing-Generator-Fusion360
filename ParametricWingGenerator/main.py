# main.py
import math
import os
import traceback
import adsk.core
import adsk.fusion

import fusion_utils as futils
from input_parameters import (
    AirfoilParams,
    RibParams,
    SkinParams,
    SparParams,
    WingGeometryParams,
    WingProjectParams,
)
import assembly

CMD_ID = "ParametricWingGeneratorCmd"
CMD_NAME = "Generate Parametric Wing"
CMD_DESC = "Generate a complete 3D parametric aircraft wing assembly (spars, ribs, skins, left/right)."
PANEL_ID = "SolidCreatePanel"

_handlers = []


def _get_mm(inputs: adsk.core.CommandInputs, input_id: str) -> float:
    """Read a Fusion ValueCommandInput (internal cm) as millimeters."""
    val_in = adsk.core.ValueCommandInput.cast(inputs.itemById(input_id))
    return val_in.value * futils.CM_TO_MM


def _get_deg(inputs: adsk.core.CommandInputs, input_id: str) -> float:
    """Read a Fusion ValueCommandInput (internal radians) as degrees."""
    val_in = adsk.core.ValueCommandInput.cast(inputs.itemById(input_id))
    return math.degrees(val_in.value)


def _extract_params(inputs: adsk.core.CommandInputs) -> WingProjectParams:
    """Parse all Fusion 360 dialog inputs into a WingProjectParams object."""
    config_dd = adsk.core.DropDownCommandInput.cast(inputs.itemById("wing_config"))
    wing_p = WingGeometryParams(
        configuration=config_dd.selectedItem.name,
        total_wingspan_mm=_get_mm(inputs, "wingspan"),
        root_chord_mm=_get_mm(inputs, "root_chord"),
        tip_chord_mm=_get_mm(inputs, "tip_chord"),
        sweep_angle_deg=_get_deg(inputs, "sweep_deg"),
        dihedral_angle_deg=_get_deg(inputs, "dihedral_deg"),
        incidence_angle_deg=_get_deg(inputs, "incidence_deg"),
    )

    root_file = adsk.core.StringValueCommandInput.cast(inputs.itemById("root_file")).value.strip()
    tip_file = adsk.core.StringValueCommandInput.cast(inputs.itemById("tip_file")).value.strip()
    airfoil_p = AirfoilParams(
        root_airfoil=adsk.core.StringValueCommandInput.cast(inputs.itemById("root_af")).value.strip(),
        tip_airfoil=adsk.core.StringValueCommandInput.cast(inputs.itemById("tip_af")).value.strip(),
        root_coord_file=root_file if root_file else None,
        tip_coord_file=tip_file if tip_file else None,
        root_thickness_pct=adsk.core.FloatSpinnerCommandInput.cast(inputs.itemById("root_thick")).value,
        tip_thickness_pct=adsk.core.FloatSpinnerCommandInput.cast(inputs.itemById("tip_thick")).value,
        chord_scaling=adsk.core.FloatSpinnerCommandInput.cast(inputs.itemById("chord_scale")).value,
    )

    spar_p = SparParams(
        num_spars=adsk.core.IntegerSpinnerCommandInput.cast(inputs.itemById("num_spars")).value,
        front_spar_pos_pct=adsk.core.FloatSpinnerCommandInput.cast(inputs.itemById("front_spar_pct")).value,
        rear_spar_pos_pct=adsk.core.FloatSpinnerCommandInput.cast(inputs.itemById("rear_spar_pct")).value,
        spar_thickness_mm=_get_mm(inputs, "spar_thick"),
        spar_height_mm=_get_mm(inputs, "spar_height"),
        material=adsk.core.StringValueCommandInput.cast(inputs.itemById("spar_mat")).value.strip(),
    )

    rib_p = RibParams(
        use_spacing=adsk.core.BoolValueCommandInput.cast(inputs.itemById("use_rib_spacing")).value,
        num_ribs=adsk.core.IntegerSpinnerCommandInput.cast(inputs.itemById("num_ribs")).value,
        rib_spacing_mm=_get_mm(inputs, "rib_spacing"),
        rib_thickness_mm=_get_mm(inputs, "rib_thick"),
        material=adsk.core.StringValueCommandInput.cast(inputs.itemById("rib_mat")).value.strip(),
        spar_cutouts=adsk.core.BoolValueCommandInput.cast(inputs.itemById("spar_cutouts")).value,
        lightening_holes=adsk.core.BoolValueCommandInput.cast(inputs.itemById("lightening_holes")).value,
    )

    skin_p = SkinParams(
        skin_thickness_mm=_get_mm(inputs, "skin_thick"),
        generate_upper_skin=adsk.core.BoolValueCommandInput.cast(inputs.itemById("upper_skin")).value,
        generate_lower_skin=adsk.core.BoolValueCommandInput.cast(inputs.itemById("lower_skin")).value,
        leading_edge_closure=adsk.core.BoolValueCommandInput.cast(inputs.itemById("le_closure")).value,
        trailing_edge_closure=adsk.core.BoolValueCommandInput.cast(inputs.itemById("te_closure")).value,
        material=adsk.core.StringValueCommandInput.cast(inputs.itemById("skin_mat")).value.strip(),
    )

    export_step = adsk.core.BoolValueCommandInput.cast(inputs.itemById("export_step")).value
    step_path = None
    if export_step:
        step_path = os.path.join(
            os.path.expanduser("~"), "Desktop", "ParametricWingOutput", "Parametric_Wing.step"
        )

    return WingProjectParams(
        wing=wing_p, airfoil=airfoil_p, spar=spar_p, rib=rib_p, skin=skin_p, export_step_path=step_path
    )


class WingCommandExecuteHandler(adsk.core.CommandEventHandler):
    def __init__(self):
        super().__init__()

    def notify(self, args: adsk.core.CommandEventArgs):
        app = adsk.core.Application.get()
        ui = app.userInterface
        try:
            params = _extract_params(args.command.commandInputs)
            params.validate()
            result = assembly.build_wing_assembly(params)

            msg = f"Wing assembly generated successfully!\n\nDesign Report:\n{result['report_path']}"
            if result["step_path"]:
                msg += f"\n\nSTEP Export:\n{result['step_path']}"
            ui.messageBox(msg, "Parametric Wing Generator")
        except Exception as exc:
            futils.show_error(ui, "Wing Generation Failed", exc)


class WingCommandCreatedHandler(adsk.core.CommandCreatedEventHandler):
    def __init__(self):
        super().__init__()

    def notify(self, args: adsk.core.CommandCreatedEventArgs):
        app = adsk.core.Application.get()
        ui = app.userInterface
        try:
            cmd = args.command
            cmd.okButtonText = "Generate Wing"
            inputs = cmd.commandInputs

            # --- Tab 1: Wing Geometry ---
            tab_wing = inputs.addTabCommandInput("tab_wing", "Wing")
            w_in = tab_wing.children
            dd = w_in.addDropDownCommandInput(
                "wing_config", "Configuration", adsk.core.DropDownStyles.TextListDropDownStyle
            )
            dd.listItems.add("Tapered", True)
            dd.listItems.add("Straight", False)
            dd.listItems.add("Swept", False)

            w_in.addValueInput("wingspan", "Total Wingspan", "mm", adsk.core.ValueInput.createByReal(futils.mm_to_cm(1600.0)))
            w_in.addValueInput("root_chord", "Root Chord", "mm", adsk.core.ValueInput.createByReal(futils.mm_to_cm(240.0)))
            w_in.addValueInput("tip_chord", "Tip Chord", "mm", adsk.core.ValueInput.createByReal(futils.mm_to_cm(140.0)))
            w_in.addValueInput("sweep_deg", "Sweep Angle", "deg", adsk.core.ValueInput.createByReal(futils.deg_to_rad(12.0)))
            w_in.addValueInput("dihedral_deg", "Dihedral Angle", "deg", adsk.core.ValueInput.createByReal(futils.deg_to_rad(4.0)))
            w_in.addValueInput("incidence_deg", "Incidence Angle", "deg", adsk.core.ValueInput.createByReal(futils.deg_to_rad(2.0)))

            # --- Tab 2: Airfoil ---
            tab_af = inputs.addTabCommandInput("tab_af", "Airfoil")
            a_in = tab_af.children
            a_in.addStringValueInput("root_af", "Root Airfoil (NACA/Clark-Y)", "NACA 2412")
            a_in.addStringValueInput("tip_af", "Tip Airfoil (NACA/Clark-Y)", "NACA 0012")
            a_in.addStringValueInput("root_file", "Root .dat/.csv Path (optional)", "")
            a_in.addStringValueInput("tip_file", "Tip .dat/.csv Path (optional)", "")
            a_in.addFloatSpinnerCommandInput("root_thick", "Root Thickness (%)", "", 4.0, 30.0, 0.5, 12.0)
            a_in.addFloatSpinnerCommandInput("tip_thick", "Tip Thickness (%)", "", 4.0, 30.0, 0.5, 12.0)
            a_in.addFloatSpinnerCommandInput("chord_scale", "Chord Scaling", "", 0.2, 5.0, 0.1, 1.0)

            # --- Tab 3: Spars ---
            tab_spar = inputs.addTabCommandInput("tab_spar", "Spars")
            s_in = tab_spar.children
            s_in.addIntegerSpinnerCommandInput("num_spars", "Number of Spars", 1, 6, 1, 2)
            s_in.addFloatSpinnerCommandInput("front_spar_pct", "Front Spar (% Chord)", "", 5.0, 80.0, 1.0, 25.0)
            s_in.addFloatSpinnerCommandInput("rear_spar_pct", "Rear Spar (% Chord)", "", 15.0, 90.0, 1.0, 65.0)
            s_in.addValueInput("spar_thick", "Spar Thickness", "mm", adsk.core.ValueInput.createByReal(futils.mm_to_cm(4.0)))
            s_in.addValueInput("spar_height", "Max Spar Height", "mm", adsk.core.ValueInput.createByReal(futils.mm_to_cm(18.0)))
            s_in.addStringValueInput("spar_mat", "Spar Material", "Aluminum 6061")

            # --- Tab 4: Ribs ---
            tab_rib = inputs.addTabCommandInput("tab_rib", "Ribs")
            r_in = tab_rib.children
            r_in.addBoolValueInput("use_rib_spacing", "Use Rib Spacing (instead of count)", True, "", False)
            r_in.addIntegerSpinnerCommandInput("num_ribs", "Number of Ribs (per side)", 2, 40, 1, 8)
            r_in.addValueInput("rib_spacing", "Rib Spacing", "mm", adsk.core.ValueInput.createByReal(futils.mm_to_cm(100.0)))
            r_in.addValueInput("rib_thick", "Rib Thickness", "mm", adsk.core.ValueInput.createByReal(futils.mm_to_cm(3.0)))
            r_in.addBoolValueInput("spar_cutouts", "Spar Attachment Cutouts", True, "", True)
            r_in.addBoolValueInput("lightening_holes", "Lightening Holes", True, "", True)
            r_in.addStringValueInput("rib_mat", "Rib Material", "Balsa")

            # --- Tab 5: Skin & Export ---
            tab_skin = inputs.addTabCommandInput("tab_skin", "Skin & Export")
            k_in = tab_skin.children
            k_in.addValueInput("skin_thick", "Skin Thickness", "mm", adsk.core.ValueInput.createByReal(futils.mm_to_cm(1.5)))
            k_in.addBoolValueInput("upper_skin", "Upper Wing Skin", True, "", True)
            k_in.addBoolValueInput("lower_skin", "Lower Wing Skin", True, "", True)
            k_in.addBoolValueInput("le_closure", "Leading-Edge Closure", True, "", True)
            k_in.addBoolValueInput("te_closure", "Trailing-Edge Closure", True, "", True)
            k_in.addStringValueInput("skin_mat", "Skin Material", "Carbon Fiber")
            k_in.addBoolValueInput("export_step", "Export STEP to Desktop", True, "", True)

            on_execute = WingCommandExecuteHandler()
            cmd.execute.add(on_execute)
            _handlers.append(on_execute)
        except Exception as exc:
            futils.show_error(ui, "Dialog Creation Error", exc)


def start():
    """Register the Generate Parametric Wing button in Fusion 360's Solid -> Create panel."""
    app = adsk.core.Application.get()
    ui = app.userInterface

    cmd_def = ui.commandDefinitions.itemById(CMD_ID)
    if not cmd_def:
        cmd_def = ui.commandDefinitions.addButtonDefinition(CMD_ID, CMD_NAME, CMD_DESC)

    on_created = WingCommandCreatedHandler()
    cmd_def.commandCreated.add(on_created)
    _handlers.append(on_created)

    panel = ui.allToolbarPanels.itemById(PANEL_ID)
    if panel and not panel.controls.itemById(CMD_ID):
        panel.controls.addCommand(cmd_def)


def stop():
    """Clean up UI controls and command definitions when the Add-In stops."""
    app = adsk.core.Application.get()
    ui = app.userInterface

    panel = ui.allToolbarPanels.itemById(PANEL_ID)
    if panel:
        ctrl = panel.controls.itemById(CMD_ID)
        if ctrl:
            ctrl.deleteMe()

    cmd_def = ui.commandDefinitions.itemById(CMD_ID)
    if cmd_def:
        cmd_def.deleteMe()

    _handlers.clear()