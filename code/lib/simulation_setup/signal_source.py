
# =========================================
# Imports and defines
# =========================================

import numpy as np
from scipy.signal import firwin, lfilter

# =========================================
# Classes and functions
# =========================================

def create_baseband_filter(bandwidth, sample_freq, n_taps):
    """Low pass FIR (Hamming) that limits the noise source to the signal bandwidth.
    firwin's cutoff is relative to Nyquist, so bandwidth / sample_freq is the one sided band edge."""
    cutoff = bandwidth / sample_freq
    return firwin(numtaps = n_taps, cutoff = cutoff, window = "hamming")

def create_baseband_signal(taps, n_samples):
    """Band limited complex Gaussian signal of unit power: unit power white complex noise through the baseband FIR.
    The filter starts from a zero state, so its first len(taps) outputs are a weak transient and are dropped, and
    the output is divided by the filter's power gain (sum of taps squared) so the signal power is 1."""
    n_total = n_samples + len(taps)
    noise = (np.random.normal(0, 1, n_total) + 1j * np.random.normal(0, 1, n_total)) / np.sqrt(2)
    filtered = lfilter(taps, 1.0, noise)[len(taps):]
    return filtered / np.sqrt(np.sum(taps ** 2))
