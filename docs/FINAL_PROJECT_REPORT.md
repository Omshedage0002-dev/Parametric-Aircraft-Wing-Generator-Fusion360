# Final Project Report: Parametric Aircraft Wing Generator

[![Platform](https://img.shields.io/badge/Platform-Autodesk%20Fusion%20360-FF6F00?style=flat-square&logo=autodesk&logoColor=white)]()
[![Language](https://img.shields.io/badge/Language-Python%203.x%20(Pure)-3776AB?style=flat-square&logo=python&logoColor=white)]()
[![Modeling](https://img.shields.io/badge/Geometry-Parametric%20B--Rep%20Solids-2EA043?style=flat-square)]()
[![Export](https://img.shields.io/badge/Export-STEP%20%2B%20BOM%20Report-6E40C9?style=flat-square)]()

---

## 1. Executive Summary

The **Parametric Aircraft Wing Generator** is a modular, pure-Python Add-In for **Autodesk Fusion 360** that automates the end-to-end 3D solid modeling of an aircraft wing assembly. Built directly on the Fusion 360 Python API (`adsk.core` and `adsk.fusion`) with zero external `pip` dependencies, the application accepts aerodynamic and structural inputs through a native Fusion 360 dialog and generates a fully editable, timeline-based assembly containing:

* **Symmetric Wing Halves:** `Right_Wing` and XZ-mirrored `Left_Wing` components.
* **Internal Load-Bearing Structure:** Multi-spar layouts (Front, Rear, Intermediate) and spanwise ribs with automatic spar attachment cutouts and circular lightening holes.
* **Aerodynamic Envelope:** Separate solid-lofted Upper Skin, Lower Skin, Leading-Edge Closure, and Trailing-Edge Closure.
* **Automated Engineering Deliverables:** A `.step` 3D CAD export and a formatted Design Parameter & Bill of Materials (BOM) report.

---

## 2. Project Objectives & Engineering Requirements

| Requirement Category | Target Specification | Status |
| :--- | :--- | :---: |
| **Planform Flexibility** | Support Straight, Tapered, and Swept wings with span, chord, sweep, dihedral, and incidence control. | ✅ Achieved |
| **Airfoil Fidelity** | Analytical NACA 4-digit generation, built-in Clark-Y, and custom `.dat`/`.csv` coordinate import with thickness scaling. | ✅ Achieved |
| **Solid B-Rep Geometry** | Native editable Fusion 360 sketches, planes, extrusions, and lofts (no mesh-only geometry). | ✅ Achieved |
| **Structural Integrity** | Spars clamped inside local airfoil thickness; ribs inset inside wing skin with automatic spar cutouts. | ✅ Achieved |
| **Assembly Automation** | Symmetric Left/Right wing mirroring, material assignment, STEP export, and BOM reporting. | ✅ Achieved |
| **Zero External Dependencies** | Runs natively inside Fusion 360's embedded Python interpreter without `numpy` or `scipy`. | ✅ Achieved |

---

## 3. System Architecture & Data Flow

The codebase is decoupled into **10 single-responsibility modules**, isolating pure mathematical geometry from Fusion 360 API calls so aerodynamic calculations can be tested independently.

```mermaid
flowchart LR
    UI["main.py<br>Native UI Dialog"] --> VAL["input_parameters.py<br>Validation & Dataclasses"]
    VAL --> AF["airfoil_generator.py<br>NACA / Clark-Y / File"]
    AF --> GEO["wing_geometry.py<br>3D Section Engine"]
    GEO --> SP["spar_generator.py"]
    GEO --> RB["rib_generator.py"]
    GEO --> SK["skin_generator.py"]
    SP & RB & SK --> ASM["assembly.py<br>Mirror, BOM & STEP"]
    UTL["fusion_utils.py<br>API & Unit Wrappers"] -.-> SP & RB & SK & ASM
