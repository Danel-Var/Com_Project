
# =========================================
# Imports and defines
# =========================================

import numpy as np

from lib.common_functions import create_steering_vector

# =========================================
# Classes and functions
# =========================================

def h_music(R, weights, scan_angles, dist_between_ant, wavelength, signal_count):
    """Hybrid MUSIC: scan the analog combined steering vector against the noise subspace of R.
    Returns the angle of the spectrum peak and the number of multiplications this scan cost."""
    noise_subspace = extract_noise_subspace(R, signal_count)
    spectrum = calculate_h_music_spectrum(noise_subspace, weights, scan_angles, dist_between_ant, wavelength)
    multiplications = calculate_h_music_multiplications(R.shape[0], weights.shape, len(scan_angles), noise_subspace.shape[1])
    return scan_angles[np.argmax(spectrum)], multiplications

def extract_noise_subspace(R, signal_count):
    """Eigenvectors of the smallest eigenvalues; eigh returns eigenvalues in ascending order."""
    eigenvalues, eigenvectors = np.linalg.eigh(R)
    return eigenvectors[:, :-signal_count]

def calculate_h_music_spectrum(noise_subspace, weights, scan_angles, dist_between_ant, wavelength):
    """MUSIC pseudo spectrum 1 / |E_n^H a_w|^2, with a_w = W a(theta) normalized to unit length.
    All scan angles at once: one steering column per angle, so the hot loop runs inside BLAS."""
    n_antennas = weights.shape[1]
    steering = weights @ create_steering_vector(n_antennas, dist_between_ant, wavelength, scan_angles)
    steering = steering / np.linalg.norm(steering, axis = 0)
    projection = noise_subspace.conj().T @ steering
    return 1.0 / np.sum(np.abs(projection) ** 2, axis = 0)

def calculate_h_music_multiplications(matrix_size, weights_shape, n_angles, noise_dim):
    """Multiplication count of one H-MUSIC run: eigen decomposition (~4/3 n^3) plus, per scanned angle,
    the steering vector, the analog weighting (complex = 2 mults), its normalization and the projection."""
    n_antennas = weights_shape[1]
    steering_size = weights_shape[0]
    multiplications = (4 / 3) * matrix_size ** 3
    for angle in range(n_angles):
        multiplications += (n_antennas * 2
                            + weights_shape[0] * weights_shape[1] * 2
                            + 2 * steering_size
                            + noise_dim * steering_size + noise_dim - 1)
    return multiplications
