# Engineering Build Report: Parametric Aircraft Wing Generator

## 1. Objective
Develop a modular, pure-Python Autodesk Fusion 360 Add-In capable of automating the 3D solid modeling of a complete, editable aircraft wing assembly (spars, ribs, skins, and symmetric mirroring) without relying on external Python libraries (`numpy`/`scipy`).

---

## 2. Coordinate System & Unit Architecture

* **Internal API Units:** Autodesk Fusion 360's API operates strictly in **centimeters (`cm`)** and **radians**. All user inputs are collected in **millimeters (`mm`)** and **degrees (`deg`)**, then converted at the API boundary inside `fusion_utils.py`.
* **World Axes Convention:**
  * **+X:** Chordwise (Leading Edge to Trailing Edge)
  * **+Y:** Spanwise (Root at $Y = 0$ to Right Wing Tip at $Y = b/2$)
  * **+Z:** Vertical / Thickness (Dihedral lifts toward $+Z$)
  * **Mirror Plane:** Root **XZ Plane** ($Y = 0$)

---

## 3. Mathematical & Geometric Methodology

### 3.1 Airfoil Generation & Resampling
* **Cosine Spacing:** Airfoil $x$-coordinates are distributed using $x_i = \frac{1}{2}(1 - \cos(\frac{\pi i}{N-1}))$ to cluster points densely near the leading and trailing edges for smooth Fusion 360 fitted splines.
* **Closed Trailing Edge:** Standard NACA 4-digit thickness equations use $-0.1036 x^4$ instead of $-0.1015 x^4$ to enforce exact trailing-edge closure and prevent open-profile loft failures.
* **Root-to-Tip Blending:** Root and tip airfoils are resampled onto the same normalized grid so any spanwise station $\eta = y / (b/2)$ is linearly interpolated without spline twisting.

### 3.2 Structural Geometry
* **Spars:** Cross-sectional rectangles are clamped inside the local airfoil envelope minus skin thickness ($h_{\text{avail}} = h_{\text{airfoil}} - 2 t_{\text{skin}} - 0.4\text{ mm}$) to prevent protrusion through the aerodynamic surface.
* **Ribs:** Outer rib contours are inset inward by `skin_thickness_mm`. Spar cutouts and circular lightening holes are drawn on the same sketch; the largest closed profile is automatically selected for symmetric extrusion.
* **Skins & Closures:** Rather than using Fusion's `Shell` feature (which frequently fails at sharp trailing edges), Upper Skin, Lower Skin, Leading-Edge Structure, and Trailing-Edge Structure are constructed as explicit multi-section **solid lofts**.

---

## 4. Validation & Test Case Results

**Baseline Test Configuration:**
* **Planform:** Tapered Wing, Span = 1600 mm, Root Chord = 240 mm, Tip Chord = 140 mm, Sweep = 12°, Dihedral = 4°, Incidence = 2°
* **Airfoils:** Root = NACA 2412 (12%), Tip = NACA 0012 (12%)
* **Structure:** 2 Spars (25% & 65% chord, 4 mm × 18 mm), 8 Ribs/side (3 mm thick, cutouts + lightening holes), 1.5 mm Skin

**Verification:**
* All components generated as valid B-Rep solid bodies in Fusion 360's parametric timeline.
* Right Wing mirrored cleanly across the root XZ plane to form `Left_Wing`.
* Automatic BOM report and `.step` file exported without geometry errors.
