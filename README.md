# Parametric Aircraft Wing Generator (Python + Autodesk Fusion 360)

An automated, modular Autodesk Fusion 360 Add-In written in Python that generates complete, editable 3D aircraft wing assemblies from user-defined aerodynamic and structural parameters.

![Wing Isometric View](images/wing_isometric.png)

---

## Key Features

* **Full Wing Planform Control:** Supports Straight, Tapered, and Swept wings with configurable wingspan, root/tip chords, leading-edge sweep, dihedral, and incidence angles.
* **Airfoil Engine:** Built-in analytical NACA 4-digit generator (closed trailing edge), built-in Clark-Y profile, and custom `.dat` / `.csv` coordinate file parser with thickness scaling and cosine-spaced resampling.
* **Internal Structural Generation:**
  * **Spars:** Multi-spar generation (Front, Rear, and Intermediate spars) clamped automatically inside the local airfoil thickness.
  * **Ribs:** Spanwise ribs positioned by count or spacing, inset inside the wing skin, with automatic **spar attachment cutouts** and **circular lightening holes**.
* **Multi-Part Aerodynamic Skins:** Separate solid lofted components for Upper Skin, Lower Skin, Leading-Edge Closure, and Trailing-Edge Closure.
* **Symmetric Assembly & Export:** Automatically mirrors the Right Wing across the XZ plane to form the Left Wing, assigns physical materials, exports a `.step` CAD file, and generates a Design & BOM Report.

---

## Code Architecture

| Module | Responsibility |
| :--- | :--- |
| `ParametricWingGenerator.py` | Fusion 360 Add-In entry point (`run` / `stop` lifecycle) |
| `main.py` | Native Fusion 360 Command Dialog UI and event handlers |
| `input_parameters.py` | Dataclasses and engineering validation constraints |
| `airfoil_generator.py` | NACA 4-digit math, Clark-Y profile, and `.dat`/`.csv` parser |
| `wing_geometry.py` | Spanwise interpolation for taper, sweep, dihedral, and incidence |
| `spar_generator.py` | Lofted solid spar components |
| `rib_generator.py` | Extruded rib profiles with spar cutouts and lightening holes |
| `skin_generator.py` | Lofted upper/lower skins, leading-edge, and trailing-edge closures |
| `assembly.py` | Component hierarchy, XZ mirroring, STEP export, and BOM reporting |
| `fusion_utils.py` | Reusable Fusion 360 API wrappers and `mm` $\rightarrow$ `cm` unit conversion |

---

## Quick Start

1. Download or clone this repository.
2. Copy the `ParametricWingGenerator/` folder into Fusion 360's Add-Ins directory:
   * **Windows:** `%APPDATA%\Autodesk\Autodesk Fusion 360\API\AddIns\`
   * **macOS:** `~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/AddIns/`
3. Open a new Fusion 360 design and set **Document Settings -> Design Intent** to **Hybrid Design** (or **Assembly Design**).
4. Press **Shift + S**, go to **Add-Ins**, and toggle **ParametricWingGenerator** **On**.
5. Navigate to **SOLID -> CREATE -> Generate Parametric Wing**, enter your parameters, and click **Generate Wing**.

For full setup and troubleshooting, see [`docs/HOW_TO_USE.md`](docs/HOW_TO_USE.md).

---

## Results & Outputs

### 1. Internal Structure (Spars, Ribs & Cutouts)
![Internal Structure](images/wing_internal_structure.png)

### 2. Fusion 360 Parameter Dialog
![UI Dialog](images/ui_dialog.png)

### 3. Sample Outputs
* **3D CAD Export:** [`results/Parametric_Wing.step`](results/Parametric_Wing.step)
* **Design & BOM Report:** [`results/Wing_Design_Report.txt`](results/Wing_Design_Report.txt)
* **Engineering Build Report:** [`docs/BUILD_REPORT.md`](docs/BUILD_REPORT.md)

---

## Requirements

* **Autodesk Fusion 360** (Windows or macOS)
* **Python 3** (uses Fusion 360's embedded Python interpreter—no external `pip` packages required)
<div align="center">

# ✈️ Parametric Aircraft Wing Generator
### Automated 3D CAD Assembly Pipeline for Autodesk Fusion 360 & Python

[![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Fusion 360 API](https://img.shields.io/badge/Autodesk-Fusion%20360%20API-FF6F00?style=for-the-badge&logo=autodesk&logoColor=white)](https://help.autodesk.com/view/fusion360/ENU/)
[![License: MIT](https://img.shields.io/badge/License-MIT-2EA043?style=for-the-badge)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Production%20Ready-blueviolet?style=for-the-badge)]()

*Generate complete, editable 3D aircraft wing assemblies—including NACA/custom airfoils, multi-spar layouts, ribs with cutouts & lightening holes, lofted skins, symmetric mirroring, BOM reports, and STEP exports—directly inside Fusion 360.*

<br>

<img src="images/wing_isometric.png" alt="Parametric Aircraft Wing Isometric View" width="85%" />

</div>

---

## ✨ Key Capabilities

| Domain | Capabilities |
| :--- | :--- |
| **📐 Wing Planform** | Straight, Tapered, and Swept configurations with parametric **Wingspan, Root/Tip Chord, Sweep, Dihedral, and Incidence**. |
| **〰️ Airfoil Engine** | Analytical **NACA 4-digit** generator (closed trailing edge), built-in **Clark-Y**, and custom **`.dat` / `.csv`** parser with cosine-spaced resampling. |
| **🏗️ Internal Structure** | Multi-spar lofting (**Front, Rear, Intermediate**) clamped inside the airfoil envelope + spanwise **Ribs** with automatic **spar cutouts** and **lightening holes**. |
| **🛡️ Aerodynamic Skins** | Separate editable solid lofts for **Upper Skin, Lower Skin, Leading-Edge Closure, and Trailing-Edge Closure**. |
| **🪞 Assembly & Export** | Automatic **XZ-plane mirroring** (`Right_Wing` → `Left_Wing`), physical material assignment, **`.step` export**, and **Design & BOM Report**. |

---

## 🔄 Live System Pipeline (Flowchart)

```mermaid
flowchart TD
    A[🖥️ Fusion 360 UI Dialog<br>main.py] --> B[✅ Parameter Validation<br>input_parameters.py]
    B --> C[〰️ Airfoil Resampling<br>airfoil_generator.py]
    C --> D[📐 3D Planform & Section Engine<br>wing_geometry.py]

    D --> E[🏗️ Spar Generator<br>spar_generator.py]
    D --> F[🦴 Rib Generator<br>rib_generator.py<br>Cutouts + Lightening Holes]
    D --> G[🛡️ Skin Generator<br>skin_generator.py<br>Upper / Lower / LE / TE]

    E --> H[📦 Right_Wing Component<br>assembly.py]
    F --> H
    G --> H

    H --> I[🪞 XZ-Plane Mirror<br>Left_Wing Component]
    I --> J[📄 Wing_Design_Report.txt<br>Parameters & BOM]
    I --> K[📤 Parametric_Wing.step<br>3D CAD Export]

    style A fill:#1f6feb,stroke:#fff,color:#fff
    style D fill:#8957e5,stroke:#fff,color:#fff
    style H fill:#238636,stroke:#fff,color:#fff
    style I fill:#d29922,stroke:#fff,color:#fff
