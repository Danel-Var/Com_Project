
# =========================================
# Imports and defines
# =========================================

import numpy as np

from lib.simulation_setup.pole_sway import simulate_pole_sway, scale_pole_sway
from lib.simulation_setup.signal_source import create_baseband_signal
from lib.simulation_setup.hybrid_array import create_random_rf_weights, create_dft_rf_weights, receive_signal, add_receiver_noise
from lib.estimation.covariance import stack_time_frames, calculate_covariance_matrix
from lib.estimation.h_music import h_music
from lib.estimation.ekf import OscillatorEKF
from lib.grids import create_fixed_angle_grid, create_kalman_angle_grid

# =========================================
# Classes and functions
# =========================================

def run_trial(params, taps, measurement_var, repeat):
    """One pole sway realization tracked scan by scan, by H-MUSIC alone and by H-MUSIC + EKF. Each repeat gets its
    own pole seed (pole seed + repeat), so the repeats average over different wind realizations, and the same
    repeat index gives the same sway for every sweep point and measurement variance."""
    seed = params["pole_seed"] + repeat
    pole = simulate_pole_sway(params["pole"], params["duration_time"], params["R_creating_freq"], params["average_wind_speed"], seed)
    pole = scale_pole_sway(pole, params["swing_amplitude_factor"])
    kalman_filters = create_kalman_filters(params, measurement_var)
    estimates = track_pole_sway(params, taps, pole, kalman_filters)
    if not params["apply_adaptive_kalman"]:
        apply_offline_kalman(estimates, kalman_filters)
    return {"pole": pole, "estimates": estimates, "kalman_filters": kalman_filters}

def create_kalman_filters(params, measurement_var):
    """One EKF per dimension, updated once per scan (dt = 1 / R update rate)."""
    kalman_filters = []
    for dim in range(params["number_of_dimensions"]):
        kalman_filters.append(OscillatorEKF(init_state = params["init_state"],
                                            init_var = params["init_var"],
                                            measurement_var = measurement_var,
                                            process_var = params["process_var"],
                                            dt = 1 / params["R_creating_freq"],
                                            valid_angle_limit = params["valid_angle_limit"]))
    return kalman_filters

def track_pole_sway(params, taps, pole, kalman_filters):
    """Scan loop: each scan receives a full set of time frames (one per antenna in a subarray) and estimates the
    angle on the fixed grid and on the Kalman steered grid."""
    n_dims = params["number_of_dimensions"]
    true_angles = [pole["theta_d"], pole["theta_c"]]
    estimates = create_empty_estimates(n_dims)
    fixed_grid = create_fixed_angle_grid(params["fixed_grid_start"], params["fixed_grid_stop"], params["angle_res"])
    kalman_grids = [np.copy(fixed_grid) for dim in range(n_dims)]

    for scan in range(len(true_angles[0])):
        stacked_weights, covariances = receive_scan(params, taps, true_angles, scan)
        estimate_on_fixed_grid(params, covariances, stacked_weights, fixed_grid, estimates)
        estimate_on_kalman_grid(params, covariances, stacked_weights, kalman_grids, kalman_filters, estimates)
    return estimates

def receive_scan(params, taps, true_angles, scan):
    """One scan: the M = ant_per_sub_array weight configurations are applied back to back, one time frame each.
    The whole set takes well under a microsecond, so every frame sees the true angle of this scan. As in Eq. (12)
    (and Chuang et al., Eq. 16), the transmitter sends the same pilot samples under every weight configuration,
    so the stacked outputs form Z = W^H X and R is the full coherent N x N matrix.
    Returns the stacked weights and the covariance R of every dimension."""
    n_dims = params["number_of_dimensions"]
    pilot = create_baseband_signal(taps, params["samples_for_R_calc"])
    weights_per_frame = []
    received_frames = [[] for dim in range(n_dims)]
    for frame in range(params["ant_per_sub_array"]):
        weights, received = receive_frame(params, pilot, true_angles, scan, frame)
        weights_per_frame.append(weights)
        for dim in range(n_dims):
            received_frames[dim].append(received[dim])
    covariances = []
    for dim in range(n_dims):
        stacked_frames = stack_time_frames(received_frames[dim])
        covariances.append(calculate_covariance_matrix(stacked_frames))
    return np.vstack(weights_per_frame), covariances

def receive_frame(params, signal, true_angles, scan, frame):
    """One time frame: the pilot signal through new analog weights, received from the true angle of every dimension."""
    if params["random_phase_en"]:
        weights, weights_noisy = create_random_rf_weights(params["num_rf"], params["ant_per_sub_array"], params["phase_shifter_bits"])
    else:
        weights, weights_noisy = create_dft_rf_weights(params["num_rf"], params["ant_per_sub_array"], frame)
    received = []
    for dim in range(params["number_of_dimensions"]):
        received.append(receive_signal(weights_noisy, signal, true_angles[dim][scan], params["dist_between_ant"], params["wavelength"]))
    for dim in range(params["number_of_dimensions"]):
        received[dim] = add_receiver_noise(received[dim], params["snr_db"], params["ant_per_sub_array"])
    return weights, received

def estimate_on_fixed_grid(params, covariances, stacked_weights, fixed_grid, estimates):
    """H-MUSIC without Kalman: always scans the same fixed angle range."""
    for dim in range(params["number_of_dimensions"]):
        angle, multiplications = h_music(covariances[dim], stacked_weights, fixed_grid, params["dist_between_ant"], params["wavelength"], params["signal_count"])
        estimates["before"][dim].append(angle)
        estimates["multiplications_without_kalman"][dim].append(multiplications)

def estimate_on_kalman_grid(params, covariances, stacked_weights, kalman_grids, kalman_filters, estimates):
    """H-MUSIC on the Kalman steered grid; in adaptive mode the EKF tracks the result and sets the next grid."""
    for dim in range(params["number_of_dimensions"]):
        angle, multiplications = h_music(covariances[dim], stacked_weights, kalman_grids[dim], params["dist_between_ant"], params["wavelength"], params["signal_count"])
        estimates["multiplications_with_kalman"][dim].append(multiplications)
        if params["apply_adaptive_kalman"]:
            state, variance = kalman_filters[dim].track(angle)
            store_kalman_step(estimates, dim, state, variance)
            kalman_grids[dim] = create_kalman_angle_grid(kalman_filters[dim], params["angle_res"], params["sigma_max"])

def apply_offline_kalman(estimates, kalman_filters):
    """Non adaptive mode: run each EKF afterwards over the fixed grid estimates."""
    for dim in range(len(kalman_filters)):
        states, variances = kalman_filters[dim].track_all(np.array(estimates["before"][dim]))
        for step in range(len(states)):
            store_kalman_step(estimates, dim, states[step], variances[step])

def store_kalman_step(estimates, dim, state, variance):
    """Append one EKF state [theta, theta_dot, omega] and its variances to the estimates."""
    estimates["after"][dim].append(state[0])
    estimates["velocity"][dim].append(state[1])
    estimates["omega"][dim].append(state[2])
    estimates["var_angle"][dim].append(variance[0])
    estimates["var_velocity"][dim].append(variance[1])
    estimates["var_omega"][dim].append(variance[2])

def create_empty_estimates(n_dims):
    """Per dimension result lists of one trial."""
    keys = ["before", "after", "velocity", "omega", "var_angle", "var_velocity", "var_omega",
            "multiplications_without_kalman", "multiplications_with_kalman"]
    estimates = {}
    for key in keys:
        estimates[key] = [[] for dim in range(n_dims)]
    return estimates
