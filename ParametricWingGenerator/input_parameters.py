# input_parameters.py
from dataclasses import dataclass, field
from typing import Optional
import os


@dataclass
class WingGeometryParams:
    configuration: str = "Tapered"        # "Straight", "Tapered", "Swept"
    total_wingspan_mm: float = 1600.0     # Tip-to-tip span (mm)
    root_chord_mm: float = 240.0          # Root chord (mm)
    tip_chord_mm: float = 140.0           # Tip chord (mm)
    sweep_angle_deg: float = 12.0         # Leading-edge sweep (deg)
    dihedral_angle_deg: float = 4.0       # Dihedral angle (deg)
    incidence_angle_deg: float = 2.0      # Root incidence angle (deg)

    @property
    def half_span_mm(self) -> float:
        return self.total_wingspan_mm / 2.0


@dataclass
class AirfoilParams:
    root_airfoil: str = "NACA 2412"
    tip_airfoil: str = "NACA 0012"
    root_coord_file: Optional[str] = None  # Path to custom .dat or .csv
    tip_coord_file: Optional[str] = None   # Path to custom .dat or .csv
    root_thickness_pct: float = 12.0       # Override thickness (%)
    tip_thickness_pct: float = 12.0        # Override thickness (%)
    chord_scaling: float = 1.0             # Global chord scale factor
    num_points: int = 80                   # Cosine-spaced points per surface


@dataclass
class SparParams:
    num_spars: int = 2                     # >= 2 (Front, Rear, + Intermediates)
    front_spar_pos_pct: float = 25.0       # % chord from LE
    rear_spar_pos_pct: float = 65.0        # % chord from LE
    spar_thickness_mm: float = 4.0         # Chordwise width (mm)
    spar_height_mm: float = 18.0           # Max height (clamped to local airfoil)
    material: str = "Aluminum 6061"


@dataclass
class RibParams:
    use_spacing: bool = False              # False = use num_ribs, True = use rib_spacing_mm
    num_ribs: int = 8                      # Ribs per half-wing
    rib_spacing_mm: float = 100.0          # Spanwise spacing (mm)
    rib_thickness_mm: float = 3.0          # Spanwise thickness (mm)
    material: str = "Balsa"
    spar_cutouts: bool = True
    lightening_holes: bool = True


@dataclass
class SkinParams:
    skin_thickness_mm: float = 1.5         # Shell/skin thickness (mm)
    generate_upper_skin: bool = True
    generate_lower_skin: bool = True
    leading_edge_closure: bool = True
    trailing_edge_closure: bool = True
    material: str = "Carbon Fiber"


@dataclass
class WingProjectParams:
    wing: WingGeometryParams = field(default_factory=WingGeometryParams)
    airfoil: AirfoilParams = field(default_factory=AirfoilParams)
    spar: SparParams = field(default_factory=SparParams)
    rib: RibParams = field(default_factory=RibParams)
    skin: SkinParams = field(default_factory=SkinParams)
    export_step_path: Optional[str] = None

    def validate(self) -> None:
        """Validate all engineering constraints. Raises ValueError on invalid input."""
        w = self.wing
        a = self.airfoil
        s = self.spar
        r = self.rib
        k = self.skin

        # 1. Wing geometry checks
        if w.configuration not in ("Straight", "Tapered", "Swept"):
            raise ValueError(f"Invalid wing configuration: {w.configuration}")
        if w.total_wingspan_mm <= 0:
            raise ValueError("Total wingspan must be greater than 0 mm.")
        if w.root_chord_mm <= 0 or w.tip_chord_mm <= 0:
            raise ValueError("Root and tip chords must be greater than 0 mm.")
        if w.configuration == "Straight":
            w.tip_chord_mm = w.root_chord_mm
            w.sweep_angle_deg = 0.0
        if not (-45.0 <= w.sweep_angle_deg <= 60.0):
            raise ValueError("Sweep angle must be between -45 and 60 degrees.")
        if not (-15.0 <= w.dihedral_angle_deg <= 25.0):
            raise ValueError("Dihedral angle must be between -15 and 25 degrees.")
        if not (-10.0 <= w.incidence_angle_deg <= 15.0):
            raise ValueError("Incidence angle must be between -10 and 15 degrees.")

        # 2. Airfoil checks
        if a.root_coord_file and not os.path.isfile(a.root_coord_file):
            raise ValueError(f"Root airfoil file not found: {a.root_coord_file}")
        if a.tip_coord_file and not os.path.isfile(a.tip_coord_file):
            raise ValueError(f"Tip airfoil file not found: {a.tip_coord_file}")
        if not (4.0 <= a.root_thickness_pct <= 30.0) or not (4.0 <= a.tip_thickness_pct <= 30.0):
            raise ValueError("Airfoil thickness must be between 4% and 30%.")
        if a.chord_scaling <= 0:
            raise ValueError("Chord scaling must be greater than 0.")

        # 3. Spar checks
        if s.num_spars < 1 or s.num_spars > 6:
            raise ValueError("Number of spars must be between 1 and 6.")
        if not (5.0 <= s.front_spar_pos_pct < s.rear_spar_pos_pct <= 90.0):
            raise ValueError("Front spar % must be less than rear spar %, within 5%–90% chord.")
        if s.spar_thickness_mm <= 0 or s.spar_height_mm <= 0:
            raise ValueError("Spar thickness and height must be positive.")

        # 4. Rib checks
        if r.use_spacing:
            if r.rib_spacing_mm <= r.rib_thickness_mm * 2:
                raise ValueError("Rib spacing must be at least twice the rib thickness.")
        else:
            if r.num_ribs < 2:
                raise ValueError("At least 2 ribs per half-wing are required.")
        if r.rib_thickness_mm <= 0:
            raise ValueError("Rib thickness must be greater than 0 mm.")

        # 5. Skin checks
        if k.skin_thickness_mm <= 0:
            raise ValueError("Skin thickness must be greater than 0 mm.")
        min_chord = min(w.root_chord_mm, w.tip_chord_mm) * a.chord_scaling
        min_thickness_mm = min_chord * (min(a.root_thickness_pct, a.tip_thickness_pct) / 100.0)
        if k.skin_thickness_mm * 2.5 >= min_thickness_mm:
            raise ValueError(
                f"Skin thickness ({k.skin_thickness_mm} mm) is too thick for the tip airfoil "
                f"thickness ({min_thickness_mm:.2f} mm) and would cause self-intersection."
            )