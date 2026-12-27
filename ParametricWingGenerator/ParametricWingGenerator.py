# ParametricWingGenerator.py
import os
import sys
import traceback
import adsk.core

# Ensure this Add-In's directory is on sys.path for clean module imports
_ADDIN_DIR = os.path.dirname(os.path.abspath(__file__))
if _ADDIN_DIR not in sys.path:
    sys.path.insert(0, _ADDIN_DIR)

import main as wing_main


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        wing_main.start()
        ui.messageBox(
            "Parametric Wing Generator loaded!\n\nGo to SOLID -> CREATE -> Generate Parametric Wing.",
            "Parametric Wing Generator"
        )
    except Exception:
        if ui:
            ui.messageBox(f"Add-In failed to start:\n{traceback.format_exc()}")


def stop(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        wing_main.stop()
    except Exception:
        if ui:
            ui.messageBox(f"Add-In failed to stop:\n{traceback.format_exc()}")