# wing_geometry.py
from dataclasses import dataclass
import math
from typing import List, Tuple

from input_parameters import WingProjectParams
import airfoil_generator as af_gen


@dataclass
class WingSection:
    """Represents a single 2D airfoil cross-section positioned in 3D world space (mm)."""
    span_y_mm: float
    eta: float                      # Normalized span position [0.0 = root, 1.0 = tip]
    chord_mm: float
    le_x_mm: float                  # Leading-edge X offset from sweep
    le_z_mm: float                  # Leading-edge Z offset from dihedral
    incidence_deg: float
    x_norm: List[float]             # Normalized x [0..1]
    z_upper_norm: List[float]       # Normalized upper z
    z_lower_norm: List[float]       # Normalized lower z

    def transform_point(self, x_n: float, z_n: float) -> Tuple[float, float]:
        """Convert normalized airfoil (x_n, z_n) to world (X_mm, Z_mm) with chord, incidence, sweep, dihedral."""
        x_local = x_n * self.chord_mm
        z_local = z_n * self.chord_mm

        # Positive incidence pitches LE up / TE down around LE
        rad = math.radians(self.incidence_deg)
        cos_a = math.cos(rad)
        sin_a = math.sin(rad)
        x_rot = x_local * cos_a + z_local * sin_a
        z_rot = -x_local * sin_a + z_local * cos_a

        return (self.le_x_mm + x_rot, self.le_z_mm + z_rot)

    def get_outer_loop_mm(self) -> List[Tuple[float, float]]:
        """Return closed outer airfoil contour [(X_mm, Z_mm), ...] for Fusion 360 sketch."""
        upper_pts = [self.transform_point(x, zu) for x, zu in zip(self.x_norm, self.z_upper_norm)]
        lower_pts = [self.transform_point(x, zl) for x, zl in zip(self.x_norm, self.z_lower_norm)]
        # TE -> Upper -> LE -> Lower -> TE
        return list(reversed(upper_pts)) + lower_pts[1:]

    def get_inner_loop_mm(self, skin_thickness_mm: float) -> List[Tuple[float, float]]:
        """
        Return an inset airfoil contour (offset inward by skin_thickness_mm) for ribs and inner skin.
        Uses vertical thickness clamping near LE/TE to prevent self-intersection.
        """
        inset_u: List[Tuple[float, float]] = []
        inset_l: List[Tuple[float, float]] = []
        offset_norm = skin_thickness_mm / max(self.chord_mm, 1e-3)

        for x, zu, zl in zip(self.x_norm, self.z_upper_norm, self.z_lower_norm):
            camber = 0.5 * (zu + zl)
            half_t = 0.5 * (zu - zl)
            new_half_t = max(half_t - offset_norm, 0.001)
            inset_u.append(self.transform_point(x, camber + new_half_t))
            inset_l.append(self.transform_point(x, camber - new_half_t))

        return list(reversed(inset_u)) + inset_l[1:]

    def eval_local_z_norm(self, x_frac: float) -> Tuple[float, float]:
        """Return interpolated normalized (z_upper, z_lower) at a given chord fraction."""
        zu = af_gen._interp_1d(x_frac, self.x_norm, self.z_upper_norm)
        zl = af_gen._interp_1d(x_frac, self.x_norm, self.z_lower_norm)
        return zu, zl


class WingGeometryEngine:
    """Computes spanwise wing sections, rib stations, and spar envelopes."""

    def __init__(self, params: WingProjectParams):
        self.params = params
        self.params.validate()

        a = params.airfoil
        self.x_grid, self.root_zu, self.root_zl = af_gen.get_airfoil_surfaces(
            a.root_airfoil, a.root_coord_file, a.root_thickness_pct, a.num_points
        )
        _, self.tip_zu, self.tip_zl = af_gen.get_airfoil_surfaces(
            a.tip_airfoil, a.tip_coord_file, a.tip_thickness_pct, a.num_points
        )

    def get_section_at_y(self, y_mm: float) -> WingSection:
        """Compute the exact WingSection at spanwise coordinate y_mm (0 <= y <= half_span)."""
        w = self.params.wing
        half_span = w.half_span_mm
        eta = max(0.0, min(1.0, y_mm / half_span))

        chord_mm = (
            w.root_chord_mm * (1.0 - eta) + w.tip_chord_mm * eta
        ) * self.params.airfoil.chord_scaling

        le_x_mm = y_mm * math.tan(math.radians(w.sweep_angle_deg))
        le_z_mm = y_mm * math.tan(math.radians(w.dihedral_angle_deg))

        z_u = [rz * (1.0 - eta) + tz * eta for rz, tz in zip(self.root_zu, self.tip_zu)]
        z_l = [rz * (1.0 - eta) + tz * eta for rz, tz in zip(self.root_zl, self.tip_zl)]

        return WingSection(
            span_y_mm=y_mm,
            eta=eta,
            chord_mm=chord_mm,
            le_x_mm=le_x_mm,
            le_z_mm=le_z_mm,
            incidence_deg=w.incidence_angle_deg,
            x_norm=self.x_grid,
            z_upper_norm=z_u,
            z_lower_norm=z_l,
        )

    def get_rib_y_positions(self) -> List[float]:
        """Calculate spanwise Y positions (mm) for all ribs on the right half-wing."""
        half_span = self.params.wing.half_span_mm
        r = self.params.rib
        margin = r.rib_thickness_mm / 2.0 + 0.5
        usable_span = half_span - 2.0 * margin

        if r.use_spacing:
            count = max(2, int(usable_span // r.rib_spacing_mm) + 1)
        else:
            count = r.num_ribs

        if count == 1:
            return [margin]
        step = usable_span / (count - 1)
        return [margin + i * step for i in range(count)]

    def get_spar_definitions(self) -> List[Tuple[str, float]]:
        """
        Return list of (spar_name, chord_fraction) for Front, Rear, and Intermediate spars.
        """
        s = self.params.spar
        f_frac = s.front_spar_pos_pct / 100.0
        r_frac = s.rear_spar_pos_pct / 100.0

        if s.num_spars == 1:
            return [("Front_Spar", f_frac)]

        spars = [("Front_Spar", f_frac)]
        num_inter = s.num_spars - 2
        for i in range(1, num_inter + 1):
            frac = f_frac + (r_frac - f_frac) * (i / (num_inter + 1))
            spars.append((f"Intermediate_Spar_{i}", frac))
        spars.append(("Rear_Spar", r_frac))
        return spars

    def get_spar_rect_at_section(
        self,
        section: WingSection,
        chord_frac: float
    ) -> List[Tuple[float, float]]:
        """
        Compute the 4 corner points [(X_mm, Z_mm), ...] of a rectangular spar cross-section
        at the given WingSection, clamped inside the upper/lower skins.
        """
        s = self.params.spar
        skin_t = self.params.skin.skin_thickness_mm

        zu_norm, zl_norm = section.eval_local_z_norm(chord_frac)
        local_airfoil_h = (zu_norm - zl_norm) * section.chord_mm
        avail_h = max(local_airfoil_h - 2.0 * skin_t - 0.4, 1.0)
        actual_h = min(s.spar_height_mm, avail_h)

        half_h_norm = (actual_h / 2.0) / section.chord_mm
        half_w_norm = (s.spar_thickness_mm / 2.0) / section.chord_mm
        z_mid_norm = 0.5 * (zu_norm + zl_norm)

        corners_norm = [
            (chord_frac - half_w_norm, z_mid_norm - half_h_norm),
            (chord_frac + half_w_norm, z_mid_norm - half_h_norm),
            (chord_frac + half_w_norm, z_mid_norm + half_h_norm),
            (chord_frac - half_w_norm, z_mid_norm + half_h_norm),
        ]
        return [section.transform_point(xn, zn) for xn, zn in corners_norm]