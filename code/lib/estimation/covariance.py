
# =========================================
# Imports and defines
# =========================================

import numpy as np

# =========================================
# Classes and functions
# =========================================

def stack_time_frames(frames):
    """Stack the time frames (num_rf x n_samples each) on top of each other, Z = W^H X of Eq. (12). Every frame
    carries the same pilot samples, so column t holds all N weighted outputs of sample t."""
    return np.vstack(frames)

def calculate_covariance_matrix(samples):
    """Sample covariance R = X X^H / n_columns."""
    return samples @ samples.conj().T / samples.shape[1]
