
# =========================================
# Imports and defines
# =========================================

import copy

import matplotlib.pyplot as plt

from lib.config_parser import xml_parser, get_bool, get_float_list, get_float_dict
from lib.common_functions import calculate_theta_max, save_run_parameters_md
from lib.simulation_setup.signal_source import create_baseband_filter
from lib.run_trial import run_trial
from lib.scoring import score_trial, summarize_trials
from lib.plots import (apply_paper_style, plot_pole_sway, plot_simulation, plot_error_histogram, plot_complexity,
                       plot_processing_time, plot_rmse_vs_x, plot_outage_ratio_vs_x)

# x axis label of each sweep, as in the paper
SWEEP_LABELS = {
    "samples_for_R_calc": "Samples per RF chain",
    "R_creating_freq": "DOA estimation rate (Hz)",
    "angle_res": r"H-MUSIC grid resolution $\Delta\theta$ ($^{\circ}$)",
    "snr_db": "SNR (dB)",
    "num_rf": r"Number of RF chains $N_{rf}$",
    "average_wind_speed": "Average wind speed (m/s)",
}

# =========================================
# Classes and functions
# =========================================

def music_kalman_algo(config_path, run_dir):
    """Hybrid array H-MUSIC + EKF pole sway tracking: sweep one parameter for every measurement variance,
    repeat each point, and report RMSE and link outage. Saves the figures when run_dir is given, and returns
    the results: the summary and the last trial (example) of every measurement variance and sweep point."""
    config = xml_parser(config_path)
    params = read_parameters(config)
    if run_dir is not None:
        save_run_parameters_md(run_dir, "music_kalman_algo", config)
    apply_paper_style()
    taps = create_baseband_filter(params["bandwidth"], params["sample_freq"], params["fir_taps"])
    sweep_name = params["sweep_name"]
    sweep_values = params["sweep_values"]
    measurement_vars = params["measurement_vars"]

    rmse_vs_sweep = [[], []]
    link_outage_vs_sweep = [[], []]
    summaries = []
    examples = []
    for var_index, measurement_var in enumerate(measurement_vars):
        rmse_before_per_value = []
        rmse_after_per_value = []
        summaries.append([])
        examples.append([])
        for value_index, value in enumerate(sweep_values):
            print(f"measurement var {measurement_var} ({var_index + 1}/{len(measurement_vars)}), "
                  f"{sweep_name} = {value} ({value_index + 1}/{len(sweep_values)})")
            point_params = create_sweep_point_params(params, sweep_name, value)
            scores = []
            for repeat in range(params["number_of_repeats"]):
                trial = run_trial(point_params, taps, measurement_var, repeat)
                score = score_trial(point_params, trial)
                report_trial(point_params, trial, score, run_dir)
                scores.append(score)
            summary = summarize_trials(point_params, scores)
            summaries[var_index].append(summary)
            examples[var_index].append({"params": point_params, "trial": trial, "score": score})
            rmse_before_per_value.append(summary["rmse_before"])
            rmse_after_per_value.append(summary["rmse_after"])
            link_outage_vs_sweep[0].append(summary["link_outage_before"])
            link_outage_vs_sweep[1].append(summary["link_outage_after"])
        rmse_vs_sweep[0].append(rmse_before_per_value)
        rmse_vs_sweep[1].append(rmse_after_per_value)

    report_sweep(params, rmse_vs_sweep, link_outage_vs_sweep, run_dir)
    plt.show()
    return {"params": params, "summaries": summaries, "examples": examples}

def read_parameters(config):
    """Unpack the XML config (strings) into one flat dict of typed parameters."""
    communication = config["communication"]
    array = config["array"]
    simulation = config["simulation"]
    kalman = config["kalman"]
    link_outage = config["link_outage"]
    sweep = config["sweep"]
    plots = config["plots"]

    params = {}
    params["rf_freq"] = float(communication["rf_freq"])
    params["wavelength"] = float(communication["light_speed"]) / params["rf_freq"]
    params["bandwidth"] = float(communication["bandwidth"])

    params["sample_freq"] = float(array["sample_freq"])
    params["fir_taps"] = int(array["fir_taps"])
    params["dist_between_ant"] = params["wavelength"] * float(array["dist_between_ant_in_wavelengths"])
    params["phase_shifter_bits"] = int(array["phase_shifter_bits"])
    params["ant_per_sub_array"] = int(array["ant_per_sub_array"])
    params["num_rf"] = int(array["num_rf"])
    params["total_antennas"] = int(array["total_antennas"])
    params["random_phase_en"] = get_bool(array["random_phase_en"])

    params["number_of_dimensions"] = int(simulation["number_of_dimensions"])
    params["duration_time"] = float(simulation["duration_time"])
    params["samples_for_R_calc"] = int(simulation["samples_for_R_calc"])
    params["R_creating_freq"] = float(simulation["R_creating_freq"])
    params["angle_res"] = float(simulation["angle_res"])
    params["fixed_grid_start"] = float(simulation["fixed_grid_start"])
    params["fixed_grid_stop"] = float(simulation["fixed_grid_stop"])
    params["snr_db"] = float(simulation["snr_db"])
    params["signal_count"] = int(simulation["signal_count"])
    params["number_of_repeats"] = int(simulation["number_of_repeats"])

    params["pole"] = get_float_dict(config["pole"])
    params["average_wind_speed"] = params["pole"]["average_wind_speed"]
    params["swing_amplitude_factor"] = params["pole"]["swing_amplitude_factor"]
    params["pole_seed"] = int(params["pole"]["seed"])

    params["apply_adaptive_kalman"] = get_bool(kalman["apply_adaptive_kalman"])
    params["measurement_vars"] = get_float_list(kalman["measurement_vars"])
    params["init_state"] = get_float_list(kalman["init_state"])
    params["init_var"] = get_float_list(kalman["init_var"])
    params["process_var"] = get_float_list(kalman["process_var"])
    params["sigma_max"] = float(kalman["sigma_max"])
    params["valid_angle_limit"] = float(kalman["valid_angle_limit"])

    params["theta_max"] = calculate_theta_max(float(link_outage["aperture"]), params["wavelength"])
    params["timing"] = get_float_dict(config["timing"])

    params["sweep_name"] = sweep["name"]
    params["sweep_values"] = get_float_list(sweep[sweep["name"]])

    params["plot_the_pole"] = get_bool(plots["plot_the_pole"])
    params["plot_the_simulation"] = get_bool(plots["plot_the_simulation"])
    params["plot_error_histogram"] = get_bool(plots["plot_error_histogram"])
    params["error_histogram"] = {"skip_time": float(config["error_histogram"]["skip_time"]),
                                 "bins": int(config["error_histogram"]["bins"])}
    params["plot_complexity"] = get_bool(plots["plot_complexity"])
    params["plot_the_rmse_vs_x"] = get_bool(plots["plot_the_rmse_vs_x"])
    params["plot_the_link_outage"] = get_bool(plots["plot_the_link_outage"])
    params["plot_rows"] = {"position": get_bool(plots["plot_position"]),
                           "velocity": get_bool(plots["plot_velocity"]),
                           "omega": get_bool(plots["plot_omega"])}
    params["plot_variance"] = {"position": get_bool(plots["plot_position_variance"]),
                               "velocity": get_bool(plots["plot_velocity_variance"]),
                               "omega": get_bool(plots["plot_omega_variance"])}
    return params

def create_sweep_point_params(params, sweep_name, value):
    """Copy of the parameters with the swept one set to value (the subarray count keeps the total antennas)."""
    if sweep_name not in SWEEP_LABELS:
        raise ValueError(f"Unknown sweep ({sweep_name}), choose one of {list(SWEEP_LABELS)}")
    point_params = copy.deepcopy(params)
    if sweep_name in ("samples_for_R_calc", "num_rf"):
        value = int(value)
    point_params[sweep_name] = value
    if sweep_name == "num_rf":
        point_params["ant_per_sub_array"] = params["total_antennas"] // value
    return point_params

def report_trial(params, trial, score, run_dir):
    """Per trial plots, each group enabled from the config."""
    if params["plot_the_pole"]:
        plot_pole_sway(trial["pole"], run_dir)
    if params["plot_the_simulation"]:
        plot_simulation(params, trial, score, run_dir)
    if params["plot_error_histogram"]:
        plot_error_histogram(params, trial, run_dir)
    if params["plot_complexity"]:
        plot_complexity(params, trial, run_dir)
        plot_processing_time(params, trial, run_dir)

def report_sweep(params, rmse_vs_sweep, link_outage_vs_sweep, run_dir):
    """Sweep plots (RMSE and link outage vs the swept parameter), each group enabled from the config."""
    x_values = params["sweep_values"]
    x_label = SWEEP_LABELS[params["sweep_name"]]
    measurement_vars = params["measurement_vars"]
    if params["plot_the_rmse_vs_x"]:
        plot_rmse_vs_x(x_values, rmse_vs_sweep, measurement_vars, x_label, params["sweep_name"], run_dir)
    if params["plot_the_link_outage"]:
        plot_outage_ratio_vs_x(x_values, link_outage_vs_sweep, measurement_vars, x_label, params["sweep_name"], run_dir)
