# User Guide & Installation Manual

## 1. Installation

1. Copy the `ParametricWingGenerator` folder into your Fusion 360 Add-Ins directory:
   * **Windows:** `C:\Users\<YourUsername>\AppData\Roaming\Autodesk\Autodesk Fusion 360\API\AddIns\ParametricWingGenerator`
   * **macOS:** `~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/AddIns/ParametricWingGenerator`
2. Launch **Autodesk Fusion 360**.
3. Press **Shift + S** (or go to **Utilities -> Add-Ins -> Scripts and Add-Ins**).
4. Under the **Add-Ins** tab, locate **ParametricWingGenerator** and toggle it **On**.
5. A confirmation message will appear: *"Parametric Wing Generator loaded!"*

---

## 2. Document Preparation (Important)

Because the generator creates a multi-component assembly (`Right_Wing`, `Left_Wing`, spars, ribs, and skins), your Fusion 360 document must allow multiple components:
1. In the left **Browser**, expand **Document Settings**.
2. Hover over **Part Design**, click the **Edit** icon, and switch it to **Hybrid Design** (or **Assembly Design**).

---

## 3. Generating a Wing

1. Go to the **SOLID** workspace -> **CREATE** dropdown -> **Generate Parametric Wing**.
2. Configure your parameters across the 5 sections:
   * **1. Wing Geometry:** Select Straight, Tapered, or Swept; set Wingspan, Root/Tip Chords, Sweep, Dihedral, and Incidence.
   * **2. Airfoil:** Enter any NACA 4-digit code (e.g., `NACA 2412`, `NACA 0012`), `Clark-Y`, or paste the full path to a custom `.dat`/`.csv` airfoil file.
   * **3. Rib Parameters:** Set the number of ribs per side (or toggle *Use Rib Spacing Instead*), rib thickness, spar cutouts, and lightening holes.
   * **4. Spar Parameters:** Set the number of spars (1–6), front/rear chordwise positions (%), thickness, height, and material.
   * **5. Wing Skin & Export:** Set skin thickness, toggle Upper/Lower skins and LE/TE closures, and enable STEP export.
3. Click **Generate Wing**.

---

## 4. Locating Output Files

After generation completes, the add-in automatically saves:
* **Design & BOM Report:** `Desktop/ParametricWingOutput/Wing_Design_Report.txt`
* **STEP File (if enabled):** `Desktop/ParametricWingOutput/Parametric_Wing.step`

---

## 5. Troubleshooting

* **"Part Design documents can only contain one component":** Switch **Document Settings -> Part Design** to **Hybrid Design** before running the command.
* **Code edits not showing up:** Fusion 360 caches imported Python submodules in memory. Restart Fusion 360 after editing `.py` files.
* **Skin thickness error:** If the skin thickness is too large relative to the tip airfoil thickness, reduce `Skin Thickness` or increase `Tip Chord` / `Tip Thickness (%)`.
