
# =========================================
# Imports and defines
# =========================================

import numpy as np
from scipy.linalg import dft

from lib.common_functions import create_steering_vector

# =========================================
# Classes and functions
# =========================================

def create_random_rf_weights(num_rf, ant_per_sub_array, n_bits):
    """Block diagonal analog weights: each RF chain drives its own subarray with random quantized phases.
    Returns the ideal weights (known to the estimator) and the noisy ones the hardware really applies."""
    n_antennas = num_rf * ant_per_sub_array
    weights = np.zeros((num_rf, n_antennas), dtype = complex)
    weights_noisy = np.zeros((num_rf, n_antennas), dtype = complex)
    for rf in range(num_rf):
        noisy_phases, phases = create_random_phase_shifter_values(ant_per_sub_array, n_bits)
        first = rf * ant_per_sub_array
        weights[rf, first:first + ant_per_sub_array] = phases
        weights_noisy[rf, first:first + ant_per_sub_array] = noisy_phases
    return weights, weights_noisy

def create_random_phase_shifter_values(n_values, n_bits):
    """Uniform random phases from the n_bits phase shifter levels, plus Gaussian phase error of half a level."""
    n_levels = 2 ** n_bits
    resolution = 2 * np.pi / n_levels
    levels = np.array([resolution * i for i in range(n_levels)])
    phases = np.random.choice(levels, size = n_values, replace = True)
    phase_error = np.random.normal(loc = 0, scale = resolution / 2, size = n_values)
    return np.exp(1j * (phases + phase_error)), np.exp(1j * phases)

def create_dft_rf_weights(num_rf, ant_per_sub_array, frame_index):
    """Deterministic weights: frame_index picks the next num_rf rows of the full array DFT matrix (no phase error)."""
    n_antennas = num_rf * ant_per_sub_array
    block = frame_index % num_rf
    weights = dft(n_antennas)[block * num_rf:(block + 1) * num_rf]
    return weights, weights

def receive_signal(weights_noisy, signal, theta_deg, dist_between_ant, wavelength):
    """RF chain outputs for one plane wave: steering vector times signal, combined by the analog weights."""
    n_antennas = weights_noisy.shape[1]
    steering = create_steering_vector(n_antennas, dist_between_ant, wavelength, theta_deg)
    antenna_outputs = steering @ signal.reshape(1, -1)
    return weights_noisy @ antenna_outputs

def add_receiver_noise(received, snr_db, ant_per_sub_array):
    """Add white complex Gaussian noise at the RF chain outputs for the given SNR [dB] per antenna element.
    Each element adds noise of power 1 / SNR (unit power signal), and the unit magnitude analog weights sum the
    noise of the subarray's elements, so each RF chain output gets ant_per_sub_array / SNR."""
    snr_linear = 10 ** (snr_db / 10)
    noise_power = ant_per_sub_array / snr_linear
    noise_std = np.sqrt(noise_power / 2)
    return received + noise_std * (np.random.randn(*received.shape) + 1j * np.random.randn(*received.shape))
