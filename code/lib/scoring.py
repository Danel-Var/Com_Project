
# =========================================
# Imports and defines
# =========================================

import numpy as np

# 95% two sided confidence interval of a Gaussian, in standard deviations
CONFIDENCE_95 = 1.96

# =========================================
# Classes and functions
# =========================================

def score_trial(params, trial):
    """RMSE, per scan link outage and 95% confidence sleeves of one trial, before and after Kalman."""
    pole = trial["pole"]
    estimates = trial["estimates"]
    true_angles = [pole["theta_d"], pole["theta_c"]]
    score = {"rmse_before": [], "rmse_after": [], "link_outage_before": [], "link_outage_after": []}
    for dim in range(params["number_of_dimensions"]):
        truth = true_angles[dim]
        before = np.array(estimates["before"][dim])[:len(truth)]
        after = np.squeeze(np.array(estimates["after"][dim]))[:len(truth)]
        score["rmse_before"].append(calculate_rmse(truth, before))
        score["rmse_after"].append(calculate_rmse(truth, after))
        score["link_outage_before"].append(calculate_link_outage(truth, before, params["theta_max"]))
        score["link_outage_after"].append(calculate_link_outage(truth, after, params["theta_max"]))
    score["ci_position"] = CONFIDENCE_95 * np.sqrt(estimates["var_angle"])
    score["ci_velocity"] = CONFIDENCE_95 * np.sqrt(estimates["var_velocity"])
    score["ci_omega"] = CONFIDENCE_95 * np.sqrt(estimates["var_omega"])
    return score

def calculate_rmse(truth, estimate):
    """Root mean square error between the true and estimated angles."""
    return np.sqrt(np.mean((np.array(truth) - np.array(estimate)) ** 2))

def calculate_link_outage(truth, estimate, theta_max):
    """Per scan outage indicator: 1 when the pointing error reaches theta_max, else 0."""
    outage = []
    for n in range(len(truth)):
        if np.abs(truth[n] - estimate[n]) < theta_max:
            outage.append(0)
        else:
            outage.append(1)
    return outage

def calculate_abs_errors_after_lock(params, trial, dim):
    """Per scan absolute pointing error WO EKF and W EKF of one dimension, leaving out the first skip_time
    seconds while the EKF is still locking onto the motion."""
    pole = trial["pole"]
    estimates = trial["estimates"]
    skip_time = params["error_histogram"]["skip_time"]
    t = pole["t"]
    truth = [pole["theta_d"], pole["theta_c"]][dim]
    before = np.array(estimates["before"][dim])[:len(truth)]
    after = np.squeeze(np.array(estimates["after"][dim]))[:len(truth)]
    locked = t >= skip_time
    return np.abs(before - truth)[locked], np.abs(after - truth)[locked]

def summarize_trials(params, scores):
    """Combine the repeats of one sweep point: median RMSE and mean outage per scan, per dimension."""
    summary = {"rmse_before": [], "rmse_after": [], "link_outage_before": [], "link_outage_after": []}
    for dim in range(params["number_of_dimensions"]):
        summary["rmse_before"].append(np.median([score["rmse_before"][dim] for score in scores]))
        summary["rmse_after"].append(np.median([score["rmse_after"][dim] for score in scores]))
        summary["link_outage_before"].append(np.mean([score["link_outage_before"][dim] for score in scores], axis = 0).tolist())
        summary["link_outage_after"].append(np.mean([score["link_outage_after"][dim] for score in scores], axis = 0).tolist())
    return summary

def calculate_processing_time(params, multiplications_per_scan):
    """Time [s] to produce one angle estimate per scan: FPGA multiplications, sampling the frames for R
    and the phase shifter update."""
    timing = params["timing"]
    multiplication_time = timing["multiplication_time"]
    sample_time = timing["sample_time"]
    phase_shifter_update_time = timing["phase_shifter_update_time"]
    sampling_time = params["samples_for_R_calc"] * sample_time
    return np.array(multiplications_per_scan) * multiplication_time + sampling_time + phase_shifter_update_time

def calculate_multiplications_with_kalman(trial, dim):
    """Per scan multiplications of the Kalman path: H-MUSIC on the steered grid plus the EKF step."""
    h_music_multiplications = np.array(trial["estimates"]["multiplications_with_kalman"][dim])
    kalman_multiplications = np.array(trial["kalman_filters"][dim].multiplications)
    return h_music_multiplications + kalman_multiplications
