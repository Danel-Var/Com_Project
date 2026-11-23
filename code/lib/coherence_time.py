
# =========================================
# Imports and defines
# =========================================

import numpy as np
import matplotlib.pyplot as plt

from lib.config_parser import xml_parser, get_bool, get_float_list, get_float_dict
from lib.common_functions import calculate_theta_max, save_run_parameters_md
from lib.simulation_setup.pole_sway import simulate_pole_sway
from lib.plots import apply_paper_style, plot_coherence_time_vs_wind_speed, plot_theta_max_vs_aperture

# =========================================
# Classes and functions
# =========================================

def coherence_time(config_path, run_dir):
    """Beam coherence time of the swaying pole vs wind speed per aperture, and theta_max vs aperture.
    Plots them when <run><plot_results> is on (saved when run_dir is given), and returns the results."""
    config = xml_parser(config_path)
    if run_dir is not None:
        save_run_parameters_md(run_dir, "coherence_time", config)
    apply_paper_style()
    plot_results = get_bool(config["run"]["plot_results"])
    results = {}
    if get_bool(config["run"]["run_coherence_vs_wind_speed"]):
        wind_run = run_coherence_vs_wind_speed(config)
        results["coherence_vs_wind_speed"] = wind_run
        if plot_results:
            sweep_cfg = config["coherence_vs_wind_speed"]
            plot_coherence_time_vs_wind_speed(wind_run["wind_speeds"], wind_run["apertures"], get_bool(sweep_cfg["plot_theta_d"]),
                                              get_bool(sweep_cfg["plot_theta_c"]), run_dir)
    if get_bool(config["run"]["run_theta_max_vs_aperture"]):
        aperture_run = run_theta_max_vs_aperture(config)
        results["theta_max_vs_aperture"] = aperture_run
        if plot_results:
            plot_theta_max_vs_aperture(aperture_run["apertures"], aperture_run["theta_max"], run_dir)
    plt.show()
    return results

def run_coherence_vs_wind_speed(config):
    """Mean coherence time over random pole realizations, for every wind speed and array size."""
    array_cfg = config["array"]
    sweep_cfg = config["coherence_vs_wind_speed"]
    pole_cfg = get_float_dict(config["pole"])
    carrier_freq = float(array_cfg["carrier_freq"])
    light_speed = float(array_cfg["light_speed"])
    array_lengths = get_float_list(array_cfg["array_lengths"])
    wind_speeds = np.linspace(float(sweep_cfg["wind_speed_start"]), float(sweep_cfg["wind_speed_stop"]), int(sweep_cfg["wind_speed_count"]))
    smoothing_window = int(sweep_cfg["smoothing_window"])

    theta_max_values = []
    for array_length in array_lengths:
        ant_num = calculate_ant_num(carrier_freq, light_speed, array_length)
        theta_max_values.append(calculate_theta_max(array_length, light_speed / carrier_freq))
        print(f"aperture {array_length} m -> M = {int(ant_num)} per axis, theta_max = {theta_max_values[-1]:.4f} deg")
    coherence_d = [[] for array_length in array_lengths]
    coherence_c = [[] for array_length in array_lengths]
    for wind_speed in wind_speeds:
        print(f"wind speed {wind_speed:.1f} m/s")
        means_d, means_c = calculate_mean_coherence_times(pole_cfg, sweep_cfg, wind_speed, theta_max_values)
        for index in range(len(array_lengths)):
            coherence_d[index].append(means_d[index])
            coherence_c[index].append(means_c[index])

    results = []
    for index, array_length in enumerate(array_lengths):
        results.append({"array_length": array_length,
                        "ant_num": calculate_ant_num(carrier_freq, light_speed, array_length),
                        "coherence_d": apply_moving_average(coherence_d[index], smoothing_window),
                        "coherence_c": apply_moving_average(coherence_c[index], smoothing_window)})
    return {"wind_speeds": wind_speeds, "apertures": results}

def calculate_ant_num(carrier_freq, light_speed, array_length):
    """Number of half wavelength spaced elements that fit in the array length."""
    wavelength = light_speed / carrier_freq
    return np.round(array_length * 2 / wavelength)

def calculate_mean_coherence_times(pole_cfg, sweep_cfg, wind_speed, theta_max_values):
    """Mean coherence time along and across the wind over the repeats, for every aperture's theta_max (inf when
    the beam never left). Each pole realization is made once and checked against all apertures."""
    duration_time = float(sweep_cfg["duration_time"])
    sample_rate = float(sweep_cfg["sample_rate"])
    number_of_repeats = int(sweep_cfg["number_of_repeats"])
    times_d = [[] for theta_max in theta_max_values]
    times_c = [[] for theta_max in theta_max_values]
    for repeat in range(number_of_repeats):
        pole = simulate_pole_sway(pole_cfg, duration_time, sample_rate, wind_speed, seed = repeat)
        for index, theta_max in enumerate(theta_max_values):
            time_d = find_beam_coherence_time(pole["theta_d"], theta_max, sample_rate)
            time_c = find_beam_coherence_time(pole["theta_c"], theta_max, sample_rate)
            if time_d is not None:
                times_d[index].append(time_d)
            if time_c is not None:
                times_c[index].append(time_c)
    means_d = [np.mean(times) if times else np.inf for times in times_d]
    means_c = [np.mean(times) if times else np.inf for times in times_c]
    return means_d, means_c

def find_beam_coherence_time(theta, theta_max, sample_rate):
    """First time the angle moved theta_max away from its starting value, or None if it never did."""
    for n in range(len(theta)):
        if np.abs(theta[n] - theta[0]) >= theta_max:
            return n / sample_rate
    return None

def apply_moving_average(values, window_length):
    """Moving average over neighbouring wind speeds, same length as the input."""
    window = np.ones(window_length) / window_length
    return np.convolve(values, window, "same")

def run_theta_max_vs_aperture(config):
    """Maximum tolerated misalignment for a range of apertures (paper Fig. 4)."""
    array_cfg = config["array"]
    aperture_cfg = config["theta_max_vs_aperture"]
    wavelength = float(array_cfg["light_speed"]) / float(array_cfg["carrier_freq"])
    apertures = np.linspace(float(aperture_cfg["aperture_start"]), float(aperture_cfg["aperture_stop"]), int(aperture_cfg["aperture_count"]))
    theta_max_values = []
    for aperture in apertures:
        theta_max_values.append(calculate_theta_max(aperture, wavelength))
    return {"apertures": apertures, "theta_max": theta_max_values}
