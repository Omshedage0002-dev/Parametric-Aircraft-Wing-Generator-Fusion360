# Parametric Aircraft Wing Generator (Python + Autodesk Fusion 360)

[![Python 3.x](https://img.shields.io/badge/Python-3.x-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Autodesk Fusion 360 API](https://img.shields.io/badge/Autodesk-Fusion%20360%20API-FF6F00?style=flat-square&logo=autodesk&logoColor=white)](https://help.autodesk.com/view/fusion360/ENU/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Pure%20Python-2EA043?style=flat-square)]()
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=flat-square)](LICENSE)

An automated, modular Autodesk Fusion 360 Add-In written in pure Python that generates complete, editable 3D aircraft wing assemblies—including NACA/custom airfoils, multi-spar layouts, ribs with cutouts and lightening holes, lofted skins, symmetric mirroring, BOM reports, and STEP exports—directly inside Fusion 360.

![Parametric Aircraft Wing Isometric View](images/wing_isometric.png)

---

## Key Capabilities

| Domain | Engineering Features |
| :--- | :--- |
| **Wing Planform** | Straight, Tapered, and Swept configurations with parametric **Wingspan, Root/Tip Chord, Sweep, Dihedral, and Incidence**. |
| **Airfoil Engine** | Analytical **NACA 4-digit** generator (closed trailing edge), built-in **Clark-Y**, and custom **`.dat` / `.csv`** parser with thickness scaling and cosine-spaced resampling. |
| **Internal Structure** | Multi-spar lofting (**Front, Rear, Intermediate**) clamped inside the local airfoil thickness + spanwise **Ribs** with automatic **spar cutouts** and **circular lightening holes**. |
| **Aerodynamic Skins** | Separate editable solid lofts for **Upper Skin, Lower Skin, Leading-Edge Closure, and Trailing-Edge Closure**. |
| **Assembly & Export** | Automatic **XZ-plane mirroring** (`Right_Wing` → `Left_Wing`), physical material assignment, **`.step` CAD export**, and **Design & BOM Report**. |

---

## System Pipeline (Live Flowchart)

```mermaid
flowchart TD
    A[Fusion 360 UI Dialog<br>main.py] --> B[Parameter Validation<br>input_parameters.py]
    B --> C[Airfoil Resampling<br>airfoil_generator.py]
    C --> D[3D Planform & Section Engine<br>wing_geometry.py]

    D --> E[Spar Generator<br>spar_generator.py]
    D --> F[Rib Generator<br>rib_generator.py<br>Cutouts + Lightening Holes]
    D --> G[Skin Generator<br>skin_generator.py<br>Upper / Lower / LE / TE]

    E --> H[Right_Wing Component<br>assembly.py]
    F --> H
    G --> H

    H --> I[XZ-Plane Mirror<br>Left_Wing Component]
    I --> J[Wing_Design_Report.txt<br>Parameters & BOM]
    I --> K[Parametric_Wing.step<br>3D CAD Export]

    style A fill:#1f6feb,stroke:#fff,color:#fff
    style D fill:#8957e5,stroke:#fff,color:#fff
    style H fill:#238636,stroke:#fff,color:#fff
    style I fill:#d29922,stroke:#fff,color:#fff
