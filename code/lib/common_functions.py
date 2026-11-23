
# =========================================
# Imports and defines
# =========================================

from datetime import datetime

import numpy as np

# =========================================
# Classes and functions
# =========================================

def create_steering_vector(n_antennas, dist_between_ant, wavelength, theta_deg):
    """ULA steering vector (column) of isotropic antennas for a plane wave from theta_deg.
    For an array of angles it returns one column per angle."""
    theta = np.deg2rad(theta_deg)
    antenna_index = np.arange(n_antennas).reshape(-1, 1)
    return np.exp(2j * np.pi * np.sin(theta) * antenna_index * dist_between_ant / wavelength)

def calculate_theta_max(aperture, wavelength):
    """Largest misalignment [deg] the link tolerates: half of the half power beam width 180 lambda / (pi D)
    of an aperture of length D (paper Eq. 10)."""
    half_power_beam_width = 180 * wavelength / (np.pi * aperture)
    return half_power_beam_width / 2

def save_run_parameters_md(run_dir, run_name, config):
    """Write the config used by this run as a markdown file, one table per config section."""
    lines = [f"# Run parameters - {run_name}", "", f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", ""]
    for section_name, section in config.items():
        lines.append(f"## {section_name}")
        lines.append("")
        lines.append("| Parameter | Value |")
        lines.append("|---|---|")
        for key, value in section.items():
            lines.append(f"| {key} | {value} |")
        lines.append("")
    (run_dir / "parameters.md").write_text("\n".join(lines), encoding = "utf-8")
