
# =========================================
# Imports and defines
# =========================================

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter

from lib.scoring import calculate_processing_time, calculate_multiplications_with_kalman, calculate_abs_errors_after_lock

# Paper colors, sampled from the published figures
WO_EKF_COLOR = "black"
PAPER_ORANGE = "#E8590D"
PAPER_BLUE = "#0A5ED6"
PAPER_GREEN = "#00A16B"
PAPER_MAGENTA = "#B5179E"
SERIES_COLORS = [PAPER_ORANGE, PAPER_BLUE, PAPER_GREEN, PAPER_MAGENTA]
SERIES_MARKERS = ["s", "D", "^", "v"]
GRID_MAJOR_COLOR = "#DBDBDB"
GRID_MINOR_COLOR = "#F0F0F0"
LEGEND_EDGE_COLOR = "#A1A1A1"
# PAPER_BLUE pre-blended over white (20% and 50%): EPS has no transparency, so an alpha fill would print solid
CI_BAND_COLOR = "#CEDFF7"
HISTOGRAM_BLUE = "#85AFEB"
DEG = "$^{\\circ}$"

# Paper look: LaTeX Computer Modern text, black box with inward ticks on all four sides, two level gray grid,
# thick lines with large markers, light gray legend box, x axis tight on the data
PAPER_STYLE = {
    "font.family": "serif",
    "font.serif": ["cmr10"],
    "mathtext.fontset": "cm",
    "axes.formatter.use_mathtext": True,
    "font.size": 8,
    "axes.labelsize": 8,
    "axes.titlesize": 8,
    "legend.fontsize": 7,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "text.color": "black",
    "axes.labelcolor": "black",
    "axes.edgecolor": "black",
    "axes.linewidth": 0.6,
    "axes.xmargin": 0,
    "axes.ymargin": 0.05,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "xtick.top": True,
    "ytick.right": True,
    "xtick.major.size": 3,
    "ytick.major.size": 3,
    "xtick.minor.size": 0,
    "ytick.minor.size": 0,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "lines.linewidth": 1.5,
    "lines.markersize": 6,
    "legend.frameon": True,
    "legend.fancybox": False,
    "legend.framealpha": 1,
    "legend.edgecolor": LEGEND_EDGE_COLOR,
    "legend.numpoints": 1,
    "legend.handlelength": 2.2,
    "figure.facecolor": "white",
    "savefig.dpi": 300,
}

# Paper figure sizes: one column wide, or one of two panels side by side (fonts stay the same printed size)
COLUMN_WIDTH_CM = 8.89
COLUMN_HEIGHT_CM = 6.5
PANEL_WIDTH_CM = 5.0
PANEL_HEIGHT_CM = 4.6

# =========================================
# Paper look and saving
# =========================================

def apply_paper_style():
    """Set matplotlib's global defaults to the paper's figure style; call once before plotting."""
    plt.rcParams.update(PAPER_STYLE)

def create_figure(width_cm, height_cm):
    """Figure with one axes, sized in cm."""
    return plt.subplots(figsize = (width_cm / 2.54, height_cm / 2.54), layout = "tight")

def format_axes(ax):
    """Paper axes finish: major grid in light gray, plus a fainter minor grid and plain number labels on log axes."""
    ax.set_axisbelow(True)
    ax.grid(True, which = "major", color = GRID_MAJOR_COLOR, linewidth = 0.6)
    if ax.get_xscale() == "log":
        format_log_axis(ax.xaxis, ax.get_xlim())
    if ax.get_yscale() == "log":
        format_log_axis(ax.yaxis, ax.get_ylim())
    if ax.get_xscale() == "log" or ax.get_yscale() == "log":
        ax.grid(True, which = "minor", color = GRID_MINOR_COLOR, linewidth = 0.5)

def format_log_axis(axis, limits):
    """Log axis labelled with plain numbers like the paper (0.1, 1, 10 rather than 10^-1): ticks at 1, 2, 5 per decade
    when the axis spans under two decades, otherwise only at the decades."""
    decades = np.log10(limits[1] / limits[0])
    subs = (1.0, 2.0, 5.0) if decades < 2 else (1.0,)
    axis.set_major_locator(LogLocator(base = 10, subs = subs))
    axis.set_major_formatter(FuncFormatter(lambda value, position: f"{value:g}"))
    axis.set_minor_formatter(NullFormatter())

def add_legend_above(ax):
    """Legend in a strip above the axes, like the shared legend strips above the paper's panels."""
    ax.legend(loc = "lower center", bbox_to_anchor = (0.5, 1.02), ncol = 2, fontsize = 6, borderaxespad = 0)

def plot_wo_ekf(ax, x, y):
    """The H-MUSIC alone (WO EKF) series: black dashed line with hollow circles."""
    ax.plot(x, y, "--", color = WO_EKF_COLOR, marker = "o", markerfacecolor = "white", markeredgewidth = 1.2, label = "WO EKF")

def plot_w_ekf(ax, x, y, index, label):
    """One H-MUSIC + EKF series: solid line with filled markers, color and marker by series index."""
    color = SERIES_COLORS[index % len(SERIES_COLORS)]
    marker = SERIES_MARKERS[index % len(SERIES_MARKERS)]
    ax.plot(x, y, "-", color = color, marker = marker, markersize = 5, label = label)

def save_figure(fig, run_dir, name):
    """Save png (300 dpi) and eps under run_dir\\figures without titles (the paper caption replaces them);
    nothing is saved when run_dir is None."""
    if run_dir is None:
        return
    figures_dir = run_dir / "figures"
    figures_dir.mkdir(exist_ok = True)
    stored_titles = [ax.get_title() for ax in fig.get_axes()]
    for ax in fig.get_axes():
        ax.set_title("")
    fig.savefig(figures_dir / f"{name}.png", dpi = 300)
    fig.savefig(figures_dir / f"{name}.eps", format = "eps")
    for ax, title in zip(fig.get_axes(), stored_titles):
        ax.set_title(title)

# =========================================
# Single trial plots
# =========================================

def plot_pole_sway(pole, run_dir):
    """Pole sway figures (paper Fig. 3): theta_d and theta_c over time, theta_c vs theta_d from above, and the 3D trajectory."""
    plot_pole_angle(pole["t"], pole["theta_d"], f"$\\theta_d$ ({DEG})", "$\\theta_d$ (along wind)", run_dir, "pole_sway_theta_d")
    plot_pole_angle(pole["t"], pole["theta_c"], f"$\\theta_c$ ({DEG})", "$\\theta_c$ (cross wind)", run_dir, "pole_sway_theta_c")
    plot_pole_top_view(pole, run_dir)
    plot_pole_trajectory_3d(pole, run_dir)

def plot_pole_angle(t, theta, y_label, title, run_dir, name):
    """One sway angle over time."""
    fig, ax = create_figure(PANEL_WIDTH_CM, PANEL_HEIGHT_CM)
    ax.plot(t, theta, color = PAPER_BLUE, linewidth = 0.8)
    ax.set_xlabel("Time (s)")
    ax.set_ylabel(y_label)
    ax.set_title(title)
    format_axes(ax)
    save_figure(fig, run_dir, name)

def plot_pole_top_view(pole, run_dir):
    """theta_c vs theta_d on equal symmetric axes in a square box: the pole movement seen from above."""
    fig, ax = create_figure(PANEL_WIDTH_CM, PANEL_HEIGHT_CM)
    ax.plot(pole["theta_d"], pole["theta_c"], color = PAPER_BLUE, linewidth = 0.8)
    ax.set_xlabel(f"$\\theta_d$ ({DEG})")
    ax.set_ylabel(f"$\\theta_c$ ({DEG})")
    ax.set_title("Point of view from above")
    format_axes(ax)
    limit = 1.05 * max(np.max(np.abs(pole["theta_d"])), np.max(np.abs(pole["theta_c"])))
    ax.set_xlim(-limit, limit)
    ax.set_ylim(-limit, limit)
    ax.set_aspect("equal", adjustable = "box")
    save_figure(fig, run_dir, "pole_sway_top_view")

def plot_pole_trajectory_3d(pole, run_dir):
    """theta_d, theta_c over time as a 3D line, seen from azimuth -37.5 and elevation 30."""
    fig = plt.figure(figsize = (COLUMN_WIDTH_CM / 2.54, 7.5 / 2.54))
    ax = fig.add_subplot(projection = "3d")
    ax.plot(pole["theta_d"], pole["theta_c"], pole["t"], color = PAPER_BLUE, linewidth = 1.0)
    ax.set_xlabel(f"$\\theta_d$ ({DEG})")
    ax.set_ylabel(f"$\\theta_c$ ({DEG})")
    ax.set_zlabel("Time (s)")
    ax.set_title("3D Trajectory Over Time")
    ax.view_init(elev = 30, azim = -37.5 - 90)
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.set_pane_color((1, 1, 1, 0))
        axis._axinfo["grid"]["color"] = GRID_MAJOR_COLOR
    save_figure(fig, run_dir, "pole_sway_3d_trajectory")

def plot_simulation(params, trial, score, run_dir):
    """Tracking figures per dimension (paper Figs. 7 and 10): angle (WO EKF, W EKF, true), angular velocity
    and omega, with the EKF 95% CI."""
    pole = trial["pole"]
    estimates = trial["estimates"]
    t = pole["t"]
    true_angles = [pole["theta_d"], pole["theta_c"]]
    true_velocities = [pole["velocity_d"], pole["velocity_c"]]
    true_freqs = [pole["freq_d"], pole["freq_c"]]
    dim_names = ["d", "c"]
    for dim in range(params["number_of_dimensions"]):
        kalman_angle = np.squeeze(np.array(estimates["after"][dim]))
        kalman_velocity = np.array(estimates["velocity"][dim])
        kalman_omega = np.array(estimates["omega"][dim])
        true_omega = np.ones(len(kalman_omega)) * true_freqs[dim] * 2 * np.pi
        name = dim_names[dim]
        if params["plot_rows"]["position"]:
            curves = [(estimates["before"][dim], PAPER_ORANGE, "s", "WO EKF"),
                      (kalman_angle, PAPER_BLUE, "D", "W EKF"),
                      (true_angles[dim], "black", "o", "True")]
            ci = score["ci_position"][dim] if params["plot_variance"]["position"] else None
            plot_tracking(t, curves, kalman_angle, ci, f"Angle ({DEG})", f"Position - $\\theta_{name}$", run_dir, f"position_theta_{name}")
        if params["plot_rows"]["velocity"]:
            curves = [(true_velocities[dim], "black", "o", "True"),
                      (kalman_velocity, PAPER_BLUE, "D", "W EKF")]
            ci = score["ci_velocity"][dim] if params["plot_variance"]["velocity"] else None
            plot_tracking(t, curves, kalman_velocity, ci, f"Velocity ({DEG}/s)", f"Velocity - $\\theta_{name}$", run_dir, f"velocity_theta_{name}")
        if params["plot_rows"]["omega"]:
            curves = [(true_omega, "black", "o", "True"),
                      (kalman_omega, PAPER_BLUE, "D", "W EKF")]
            ci = score["ci_omega"][dim] if params["plot_variance"]["omega"] else None
            plot_tracking(t, curves, kalman_omega, ci, "$\\omega$ (rad/s)", f"Omega - $\\omega_{name}$", run_dir, f"omega_theta_{name}")

def plot_tracking(t, curves, kalman_values, ci, y_label, title, run_dir, name):
    """One tracking figure: each curve with a marker every 10 samples, over the EKF 95% CI band drawn behind them."""
    fig, ax = create_figure(PANEL_WIDTH_CM, PANEL_HEIGHT_CM)
    for values, color, marker, label in curves:
        ax.plot(t, values, color = color, marker = marker, markersize = 3, markevery = 10, linewidth = 1.0, label = label)
    if ci is not None:
        ax.fill_between(t, kalman_values - ci, kalman_values + ci, color = CI_BAND_COLOR, linewidth = 0, zorder = 0, label = "95% CI")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel(y_label)
    ax.set_title(title)
    add_legend_above(ax)
    format_axes(ax)
    save_figure(fig, run_dir, name)

def plot_error_histogram(params, trial, run_dir):
    """Per dimension: probability of each absolute pointing error bin, WO EKF and W EKF, after the EKF lock time,
    with the outage threshold theta_max marked. Each bar is the fraction of scans whose error falls in that bin."""
    dim_names = ["d", "c"]
    n_bins = params["error_histogram"]["bins"]
    for dim in range(params["number_of_dimensions"]):
        error_before, error_after = calculate_abs_errors_after_lock(params, trial, dim)
        largest_error = max(np.max(error_before), np.max(error_after), params["theta_max"])
        bins = np.linspace(0, 1.05 * largest_error, n_bins + 1)
        name = dim_names[dim]

        fig, ax = create_figure(PANEL_WIDTH_CM, PANEL_HEIGHT_CM)
        ax.hist(error_after, bins = bins, weights = np.ones(len(error_after)) / len(error_after),
                color = HISTOGRAM_BLUE, label = "W EKF")
        ax.hist(error_before, bins = bins, weights = np.ones(len(error_before)) / len(error_before),
                histtype = "step", color = WO_EKF_COLOR, linestyle = "--", linewidth = 1.2, label = "WO EKF")
        ax.axvline(params["theta_max"], color = PAPER_ORANGE, linestyle = ":", linewidth = 1.5, label = "$\\Delta\\theta_{\\max}$")
        ax.set_xlabel(f"Absolute error ({DEG})")
        ax.set_ylabel("Probability")
        ax.set_title(f"Absolute error - $\\theta_{name}$")
        add_legend_above(ax)
        format_axes(ax)
        save_figure(fig, run_dir, f"error_histogram_theta_{name}")

def plot_complexity(params, trial, run_dir):
    """Per dimension (paper Fig. 8): multiplications per scan WO EKF (full grid) vs W EKF (steered grid + EKF),
    and the saving between them."""
    for dim in range(params["number_of_dimensions"]):
        without_kalman = np.array(trial["estimates"]["multiplications_without_kalman"][dim])
        with_kalman = calculate_multiplications_with_kalman(trial, dim)
        scans = np.arange(1, len(without_kalman) + 1)

        fig, ax = create_figure(PANEL_WIDTH_CM, PANEL_HEIGHT_CM)
        ax.plot(scans, without_kalman, "--", color = WO_EKF_COLOR, label = "WO EKF")
        ax.plot(scans, with_kalman, "-", color = PAPER_BLUE, label = "W EKF")
        ax.set_xscale("log")
        ax.set_ylim(bottom = 0)
        ax.ticklabel_format(axis = "y", style = "sci", scilimits = (0, 0))
        ax.set_xlabel("Scan index")
        ax.set_ylabel("Multiplications")
        ax.set_title(f"Number of multiplications (dim {dim + 1})")
        ax.legend(loc = "center right")
        format_axes(ax)
        save_figure(fig, run_dir, f"multiplications_res_{params['angle_res']}_d{dim + 1}")

        fig, ax = create_figure(PANEL_WIDTH_CM, PANEL_HEIGHT_CM)
        ax.plot(scans, without_kalman - with_kalman, color = PAPER_BLUE)
        ax.set_xscale("log")
        ax.ticklabel_format(axis = "y", style = "sci", scilimits = (0, 0))
        ax.set_xlabel("Scan index")
        ax.set_ylabel("Multiplications saved")
        ax.set_title(f"Multiplications saved by the EKF (dim {dim + 1})")
        format_axes(ax)
        save_figure(fig, run_dir, f"multiplications_res_{params['angle_res']}_d{dim + 1}_delta")

def plot_processing_time(params, trial, run_dir):
    """Per dimension (paper Fig. 6): scan time W EKF (solid) and WO EKF (dashed) against the coherence time
    (dotted), log-log, and the time saved by the EKF steered grid."""
    for dim in range(params["number_of_dimensions"]):
        time_without_kalman = calculate_processing_time(params, trial["estimates"]["multiplications_without_kalman"][dim])
        time_with_kalman = calculate_processing_time(params, calculate_multiplications_with_kalman(trial, dim))
        coherence_time = params["timing"]["coherence_time"]
        scans = np.arange(1, len(time_with_kalman) + 1)

        fig, ax = create_figure(PANEL_WIDTH_CM, PANEL_HEIGHT_CM)
        ax.axhline(coherence_time * 1000, color = "black", linestyle = ":", linewidth = 1.5)
        ax.text(0.97, coherence_time * 1000 * 0.8, "Coherence time", transform = ax.get_yaxis_transform(), ha = "right", va = "top", fontsize = 8)
        ax.plot(scans, time_with_kalman * 1000, "-", color = PAPER_BLUE, label = "W EKF")
        ax.plot(scans, time_without_kalman * 1000, "--", color = PAPER_BLUE, label = "WO EKF")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("Scan index")
        ax.set_ylabel("Scan time (ms)")
        ax.set_title(f"Scan time, $\\Delta\\theta = {params['angle_res']}${DEG} (dim {dim + 1})")
        add_legend_above(ax)
        format_axes(ax)
        save_figure(fig, run_dir, f"processing_time_d{dim + 1}")

        fig, ax = create_figure(PANEL_WIDTH_CM, PANEL_HEIGHT_CM)
        ax.plot(scans, (time_without_kalman - time_with_kalman) * 1000, color = PAPER_BLUE)
        ax.set_xscale("log")
        ax.set_xlabel("Scan index")
        ax.set_ylabel("Time improvement (ms)")
        ax.set_title(f"Time improvement (dim {dim + 1})")
        format_axes(ax)
        save_figure(fig, run_dir, f"processing_time_d{dim + 1}_delta")

# =========================================
# Sweep plots
# =========================================

def plot_rmse_vs_x(x_values, rmse_vs_sweep, measurement_vars, x_label, file_tag, run_dir):
    """RMSE vs the swept parameter per dimension (paper Figs. 9, 11-13, log y): WO EKF once, W EKF per
    measurement variance sigma_r^2."""
    n_dims = len(rmse_vs_sweep[0][0][0])
    for dim in range(n_dims):
        fig, ax = create_figure(PANEL_WIDTH_CM, PANEL_HEIGHT_CM)
        before = [rmse_vs_sweep[0][0][p][dim] for p in range(len(x_values))]
        plot_wo_ekf(ax, x_values, before)
        for m in range(len(measurement_vars)):
            after = [rmse_vs_sweep[1][m][p][dim] for p in range(len(x_values))]
            plot_w_ekf(ax, x_values, after, m, f"$\\sigma_r^2 = {measurement_vars[m]:g}$")
        ax.set_yscale("log")
        ax.set_xlabel(x_label)
        ax.set_ylabel(f"RMSE ({DEG})")
        ax.set_title(f"RMSE vs {file_tag} (dim {dim + 1})")
        add_legend_above(ax)
        format_axes(ax)
        save_figure(fig, run_dir, f"rmse_vs_{file_tag}_d{dim + 1}")

def plot_outage_ratio_vs_x(x_values, link_outage_vs_sweep, measurement_vars, x_label, file_tag, run_dir):
    """Outage probability (fraction of scans in outage) vs the swept parameter per dimension (paper Fig. 14, log y):
    WO EKF once, W EKF per measurement variance; ratios below 1e-3 are drawn at 1e-3 for the log axis."""
    for dim in range(2):
        fig, ax = create_figure(PANEL_WIDTH_CM, PANEL_HEIGHT_CM)
        ratio_before = []
        for x in range(len(x_values)):
            ratio_before.append(max(np.mean(link_outage_vs_sweep[0][x][dim]), 1e-3))
        plot_wo_ekf(ax, x_values, ratio_before)
        for m in range(len(measurement_vars)):
            ratio_after = []
            for x in range(len(x_values)):
                config = m * len(x_values) + x
                ratio_after.append(max(np.mean(link_outage_vs_sweep[1][config][dim]), 1e-3))
            plot_w_ekf(ax, x_values, ratio_after, m, f"$\\sigma_r^2 = {measurement_vars[m]:g}$")
        ax.set_yscale("log")
        ax.set_xlabel(x_label)
        ax.set_ylabel("Outage probability")
        ax.set_title(f"Outage probability vs {file_tag} (dim {dim + 1})")
        add_legend_above(ax)
        format_axes(ax)
        save_figure(fig, run_dir, f"outage_vs_{file_tag}_d{dim + 1}")

# =========================================
# Coherence time plots
# =========================================

def plot_coherence_time_vs_wind_speed(wind_speeds, results, plot_theta_d, plot_theta_c, run_dir):
    """Beam coherence time vs mean wind speed (paper Fig. 5, log y), one color and marker per aperture."""
    markers = ["o", "s", "^", "D"]
    fig, ax = create_figure(COLUMN_WIDTH_CM, COLUMN_HEIGHT_CM)
    for i, result in enumerate(results):
        color = [PAPER_BLUE, PAPER_ORANGE, PAPER_GREEN, PAPER_MAGENTA][i % 4]
        label = f"$D = {result['array_length'] * 100:g}$ cm ({int(result['ant_num'])} ants per axis)"
        if plot_theta_d:
            ax.plot(wind_speeds, result["coherence_d"], "-", color = color, marker = markers[i % len(markers)], markersize = 5, label = f"Along-wind, {label}")
        if plot_theta_c:
            ax.plot(wind_speeds, result["coherence_c"], "--" if plot_theta_d else "-", color = color, marker = markers[i % len(markers)], markersize = 5,
                    label = f"Cross-wind, {label}" if plot_theta_d else label)
    ax.set_yscale("log")
    ax.set_xlabel("Average wind speed (m/s)")
    ax.set_ylabel("Cross-wind coherence time (s)" if plot_theta_c and not plot_theta_d else "Coherence time (s)")
    ax.set_title("Beam coherence time vs wind speed")
    ax.legend(loc = "upper right", fontsize = 7)
    format_axes(ax)
    save_figure(fig, run_dir, "coherence_time_vs_wind_speed")

def plot_theta_max_vs_aperture(apertures, theta_max_values, run_dir):
    """Maximum tolerated misalignment vs the array aperture (paper Fig. 4, log y)."""
    fig, ax = create_figure(COLUMN_WIDTH_CM, COLUMN_HEIGHT_CM)
    ax.plot(apertures, theta_max_values, "-o", color = PAPER_BLUE, markersize = 5)
    ax.set_yscale("log")
    ax.set_xlabel("Aperture $D$ (m)")
    ax.set_ylabel(f"$\\Delta\\theta_{{\\max}}$ ({DEG})")
    ax.set_title("Maximum tolerated misalignment")
    format_axes(ax)
    save_figure(fig, run_dir, "theta_max_vs_aperture")
