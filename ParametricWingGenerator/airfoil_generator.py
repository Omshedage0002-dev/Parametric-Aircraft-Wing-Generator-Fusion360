# airfoil_generator.py
import csv
import math
import os
import re
from typing import List, Optional, Tuple


# Built-in normalized Clark-Y upper/lower coordinates (x, z_upper, z_lower)
_CLARK_Y_RAW = [
    (0.0000,  0.0000,  0.0000), (0.0050,  0.0145, -0.0093), (0.0125,  0.0235, -0.0143),
    (0.0250,  0.0341, -0.0195), (0.0500,  0.0493, -0.0249), (0.0750,  0.0604, -0.0274),
    (0.1000,  0.0691, -0.0286), (0.1500,  0.0815, -0.0288), (0.2000,  0.0890, -0.0274),
    (0.2500,  0.0928, -0.0250), (0.3000,  0.0937, -0.0226), (0.4000,  0.0897, -0.0180),
    (0.5000,  0.0803, -0.0140), (0.6000,  0.0675, -0.0100), (0.7000,  0.0522, -0.0065),
    (0.8000,  0.0357, -0.0039), (0.9000,  0.0182, -0.0022), (0.9500,  0.0092, -0.0016),
    (1.0000,  0.0000,  0.0000),
]


def generate_cosine_x_grid(num_points: int = 80) -> List[float]:
    """Generate cosine-spaced x coordinates from 0.0 (LE) to 1.0 (TE)."""
    if num_points < 20:
        raise ValueError("num_points must be at least 20 for accurate airfoil splines.")
    return [0.5 * (1.0 - math.cos(math.pi * i / (num_points - 1))) for i in range(num_points)]


def _interp_1d(x_target: float, xs: List[float], zs: List[float]) -> float:
    """Linearly interpolate z at x_target given monotonically increasing xs."""
    if x_target <= xs[0]:
        return zs[0]
    if x_target >= xs[-1]:
        return zs[-1]
    # Binary search for interval
    lo, hi = 0, len(xs) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if xs[mid] <= x_target:
            lo = mid
        else:
            hi = mid
    x0, x1 = xs[lo], xs[hi]
    if abs(x1 - x0) < 1e-12:
        return zs[lo]
    t = (x_target - x0) / (x1 - x0)
    return zs[lo] + t * (zs[hi] - zs[lo])


def generate_naca_4digit(
    code: str,
    x_grid: List[float],
    override_thickness_pct: Optional[float] = None
) -> Tuple[List[float], List[float], List[float]]:
    """
    Generate a NACA 4-digit airfoil (e.g., 'NACA 2412' or '0012') with a closed TE.
    Returns (x_grid, z_upper, z_lower).
    """
    digits = re.sub(r"[^0-9]", "", code)
    if len(digits) != 4:
        raise ValueError(f"Invalid NACA 4-digit designation: '{code}'. Expected 4 digits (e.g., NACA 2412).")

    m = int(digits[0]) / 100.0
    p = int(digits[1]) / 10.0
    t = (override_thickness_pct / 100.0) if override_thickness_pct else (int(digits[2:]) / 100.0)

    z_upper: List[float] = []
    z_lower: List[float] = []

    for x in x_grid:
        # Closed trailing-edge thickness distribution (-0.1036 instead of -0.1015)
        yt = 5.0 * t * (
            0.2969 * math.sqrt(max(x, 0.0))
            - 0.1260 * x
            - 0.3516 * (x ** 2)
            + 0.2843 * (x ** 3)
            - 0.1036 * (x ** 4)
        )

        if m == 0.0 or p == 0.0:
            yc = 0.0
            dyc_dx = 0.0
        elif x < p:
            yc = (m / (p ** 2)) * (2.0 * p * x - x ** 2)
            dyc_dx = (2.0 * m / (p ** 2)) * (p - x)
        else:
            yc = (m / ((1.0 - p) ** 2)) * ((1.0 - 2.0 * p) + 2.0 * p * x - x ** 2)
            dyc_dx = (2.0 * m / ((1.0 - p) ** 2)) * (p - x)

        theta = math.atan(dyc_dx)
        # Keep x aligned to x_grid by projecting camber + thickness vertically at small angles
        z_upper.append(yc + yt * math.cos(theta))
        z_lower.append(yc - yt * math.cos(theta))

    # Enforce exact LE and TE closure
    z_upper[0] = z_lower[0] = 0.0
    z_upper[-1] = z_lower[-1] = 0.0
    return x_grid, z_upper, z_lower


def load_airfoil_file(filepath: str, x_grid: List[float]) -> Tuple[List[float], List[float], List[float]]:
    """
    Parse a Selig-format .dat or .csv airfoil coordinate file and resample onto x_grid.
    Expected order: TE (1,0) -> Upper -> LE (0,0) -> Lower -> TE (1,0).
    """
    if not os.path.isfile(filepath):
        raise FileNotFoundError(f"Airfoil file not found: {filepath}")

    raw_pts: List[Tuple[float, float]] = []
    ext = os.path.splitext(filepath)[1].lower()

    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        if ext == ".csv":
            reader = csv.reader(f)
            for row in reader:
                if len(row) >= 2:
                    try:
                        raw_pts.append((float(row[0].strip()), float(row[1].strip())))
                    except ValueError:
                        continue
        else:
            for line in f:
                parts = line.strip().split()
                if len(parts) >= 2:
                    try:
                        x_val = float(parts[0])
                        z_val = float(parts[1])
                        # Skip Lednicer point-count header lines (values > 1.5)
                        if abs(x_val) <= 1.5 and abs(z_val) <= 1.5:
                            raw_pts.append((x_val, z_val))
                    except ValueError:
                        continue

    if len(raw_pts) < 10:
        raise ValueError(f"Airfoil file '{filepath}' contains too few valid coordinate pairs.")

    # Split at the leading edge (minimum x)
    le_idx = min(range(len(raw_pts)), key=lambda i: raw_pts[i][0])
    upper_raw = sorted(raw_pts[: le_idx + 1], key=lambda pt: pt[0])
    lower_raw = sorted(raw_pts[le_idx:], key=lambda pt: pt[0])

    if len(upper_raw) < 3 or len(lower_raw) < 3:
        raise ValueError(f"Could not separate upper and lower surfaces in '{filepath}'.")

    xu, zu = [p[0] for p in upper_raw], [p[1] for p in upper_raw]
    xl, zl = [p[0] for p in lower_raw], [p[1] for p in lower_raw]

    z_upper = [_interp_1d(x, xu, zu) for x in x_grid]
    z_lower = [_interp_1d(x, xl, zl) for x in x_grid]
    z_upper[0] = z_lower[0] = 0.0
    z_upper[-1] = z_lower[-1] = 0.0
    return x_grid, z_upper, z_lower


def scale_airfoil_thickness(
    z_upper: List[float],
    z_lower: List[float],
    target_thickness_pct: float
) -> Tuple[List[float], List[float]]:
    """Scale airfoil thickness to target_thickness_pct while preserving camber."""
    thicknesses = [zu - zl for zu, zl in zip(z_upper, z_lower)]
    current_max_t = max(thicknesses)
    if current_max_t < 1e-6:
        return z_upper, z_lower

    scale = (target_thickness_pct / 100.0) / current_max_t
    new_upper: List[float] = []
    new_lower: List[float] = []
    for zu, zl in zip(z_upper, z_lower):
        camber = 0.5 * (zu + zl)
        half_t = 0.5 * (zu - zl) * scale
        new_upper.append(camber + half_t)
        new_lower.append(camber - half_t)
    return new_upper, new_lower


def get_airfoil_surfaces(
    designation: str,
    coord_file: Optional[str],
    target_thickness_pct: float,
    num_points: int = 80
) -> Tuple[List[float], List[float], List[float]]:
    """
    Main entry point: returns normalized (x_grid, z_upper, z_lower) for an airfoil.
    Prioritizes coord_file if provided; otherwise parses Clark-Y or NACA 4-digit.
    """
    x_grid = generate_cosine_x_grid(num_points)

    if coord_file:
        _, z_u, z_l = load_airfoil_file(coord_file, x_grid)
        z_u, z_l = scale_airfoil_thickness(z_u, z_l, target_thickness_pct)
        return x_grid, z_u, z_l

    clean_name = designation.strip().upper().replace("-", " ").replace("_", " ")
    if "CLARK" in clean_name:
        cx = [p[0] for p in _CLARK_Y_RAW]
        czu = [p[1] for p in _CLARK_Y_RAW]
        czl = [p[2] for p in _CLARK_Y_RAW]
        z_u = [_interp_1d(x, cx, czu) for x in x_grid]
        z_l = [_interp_1d(x, cx, czl) for x in x_grid]
        z_u, z_l = scale_airfoil_thickness(z_u, z_l, target_thickness_pct)
        return x_grid, z_u, z_l

    return generate_naca_4digit(designation, x_grid, override_thickness_pct=target_thickness_pct)


def combine_to_closed_loop(
    x_pts: List[float],
    z_upper: List[float],
    z_lower: List[float]
) -> List[Tuple[float, float]]:
    """
    Combine upper and lower surfaces into a single closed loop:
    TE -> Upper -> LE -> Lower -> TE (without duplicating LE or TE).
    """
    upper_te_to_le = [(x_pts[i], z_upper[i]) for i in range(len(x_pts) - 1, -1, -1)]
    lower_le_to_te = [(x_pts[i], z_lower[i]) for i in range(1, len(x_pts))]
    return upper_te_to_le + lower_le_to_te