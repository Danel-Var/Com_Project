
# =========================================
# Imports and defines
# =========================================

import numpy as np

# =========================================
# Classes and functions
# =========================================

def create_fixed_angle_grid(start, stop, resolution):
    """Scan grid used without Kalman: the same angle range every scan (stop excluded)."""
    return np.arange(start, stop, resolution)

def create_kalman_angle_grid(ekf, resolution, sigma_max):
    """Scan grid around the EKF predicted angle, +-2 sigma of its predicted variance.
    Sigma is capped so the window can't grow without limit when the filter loses confidence."""
    center = ekf.x_predict[0, 0]
    sigma = np.sqrt(ekf.P_predict[0, 0])
    if sigma > sigma_max:
        sigma = sigma_max
    return np.arange(center - 2 * sigma, center + 2 * sigma, resolution)
