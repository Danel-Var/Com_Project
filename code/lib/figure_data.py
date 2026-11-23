# Turns the results of one paper figure run into the panel JSON files that the MATLAB scripts in figures_creator
# draw (outputs\figNN\data), and runs MATLAB on them (outputs\figNN\matlab).

# =========================================
# Imports and defines
# =========================================

import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
from scipy.optimize import curve_fit

from lib.scoring import calculate_processing_time, calculate_multiplications_with_kalman, calculate_abs_errors_after_lock

PROJECT_DIR = Path(__file__).parent.parent
PANELS_DIR = PROJECT_DIR / "config" / "figs_config" / "panels"
FIGURES_CREATOR_DIR = PROJECT_DIR / "figures_creator"

# Series role of each measurement variance and each grid step, as defined in figures_creator\figstyle.m
VARIANCE_ROLES = {0.2: "w02", 0.5: "w05", 1.0: "w10"}
GRID_TAGS = {0.05: "d005", 0.1: "d01", 0.8: "d08"}
ALONG = 0
CROSS = 1

# =========================================
# Writing the panels and running MATLAB
# =========================================

def write_figure_data(fig, results, fig_dir):
    """Write every panel of paper figure fig as fig_dir\\data\\<panel>.json: the paper's formatting from its
    template in config\\figs_config\\panels, with this run's results as the series."""
    data_dir = fig_dir / "data"
    data_dir.mkdir(exist_ok = True)
    for panel in FIG_PANELS[fig](results):
        spec = create_panel_spec(panel["name"], panel.get("format", {}), panel["series"])
        (data_dir / f"{panel['name']}.json").write_text(json.dumps(spec, indent = 1), encoding = "utf-8")
        print(f"wrote {data_dir / panel['name']}.json")

def update_figure_format(fig_dir):
    """Rewrite every panel JSON of fig_dir\\data with the current panel templates, keeping its series and the
    limits its run set, so a change in config\\figs_config\\panels shows up with --draw alone."""
    for data_path in sorted((fig_dir / "data").glob("*.json")):
        saved = json.loads(data_path.read_text(encoding = "utf-8"))
        spec = create_panel_spec(saved["name"], saved.get("run_format", {}), saved["series"])
        data_path.write_text(json.dumps(spec, indent = 1), encoding = "utf-8")

def create_panel_spec(name, run_format, series):
    """One panel as MATLAB reads it: its template, then the limits set by the run (kept as run_format for
    redraws), then the series."""
    spec = json.loads((PANELS_DIR / f"{name}.json").read_text(encoding = "utf-8"))
    spec.update(run_format)
    spec["run_format"] = run_format
    spec["series"] = series
    warn_outside_limits(spec)
    return spec

def run_matlab_figures(fig_dir):
    """Draw every panel JSON of fig_dir\\data into fig_dir\\matlab (eps, png, fig) with figures_creator's
    make_figures_from_dir; an older matlab folder is replaced."""
    data_dir = fig_dir / "data"
    matlab_dir = fig_dir / "matlab"
    if matlab_dir.exists():
        shutil.rmtree(matlab_dir)
    command = f"make_figures_from_dir('{data_dir}', '{matlab_dir}')"
    print(f"matlab -batch \"{command}\"")
    subprocess.run(["matlab", "-batch", command], cwd = FIGURES_CREATOR_DIR, check = True)

def create_series(x, y, role, label = None, y_low = None):
    """One curve of a panel as plain lists. Points that are not finite (e.g. an infinite coherence time) are left
    out, since JSON has no inf / NaN; with one more x than y, x are histogram bin edges and are kept whole."""
    x = np.asarray(x, dtype = float)
    y = np.asarray(y, dtype = float)
    if len(x) == len(y):
        keep = np.isfinite(x) & np.isfinite(y)
        x = x[keep]
        y = y[keep]
        if y_low is not None:
            y_low = np.asarray(y_low, dtype = float)[keep]
    series = {"x": x.tolist(), "y": y.tolist(), "role": role}
    if label is not None:
        series["label"] = label
    if y_low is not None:
        series["y_low"] = np.asarray(y_low, dtype = float).tolist()
    return series

def warn_outside_limits(spec):
    """Print a warning when a series has points outside the paper's fixed axis limits (they would be cut)."""
    for axis in ("x", "y"):
        limits = spec.get(f"{axis}lim")
        if limits is None:
            continue
        for series in spec["series"]:
            values = np.array(series[axis])
            if np.any(values < limits[0] * (1 - 1e-9)) or np.any(values > limits[1] * (1 + 1e-9)):
                print(f"warning: {spec['name']} ({series['role']}) has {axis} values outside the paper's "
                      f"{axis} limits {limits}")
                break

def get_variance_role(measurement_var):
    """Series role of an EKF measurement variance (only the paper's 0.2, 0.5 and 1 have a style)."""
    for value, role in VARIANCE_ROLES.items():
        if np.isclose(measurement_var, value):
            return role
    raise ValueError(f"No paper style for sigma_r^2 = {measurement_var}; figstyle.m has 0.2, 0.5 and 1")

def get_grid_tag(angle_res):
    """Role suffix of a grid step in Fig. 6 (d005, d01, d08)."""
    for value, tag in GRID_TAGS.items():
        if np.isclose(angle_res, value):
            return tag
    raise ValueError(f"No paper style for a grid step of {angle_res} deg; figstyle.m has 0.05, 0.1 and 0.8")

def get_reference_var_index(measurement_vars):
    """The run whose WO EKF curve is drawn: H-MUSIC alone does not depend on sigma_r^2, so the paper shows one
    WO EKF curve, taken here from the sigma_r^2 = 0.5 run (or the first run without it)."""
    for index, measurement_var in enumerate(measurement_vars):
        if np.isclose(measurement_var, 0.5):
            return index
    return 0

def get_template_bottom(name):
    """Lower y limit of a panel template, the floor for log axis values that are zero."""
    spec = json.loads((PANELS_DIR / f"{name}.json").read_text(encoding = "utf-8"))
    return spec["ylim"][0]

def get_template_right(name):
    """Upper x limit of a panel template, e.g. the largest error a histogram bins."""
    spec = json.loads((PANELS_DIR / f"{name}.json").read_text(encoding = "utf-8"))
    return spec["xlim"][1]

# =========================================
# Panels per paper figure
# =========================================

def create_fig03_panels(results):
    """Pole sway (Fig. 3): along and cross wind displacement in cm over time, and the top view."""
    pole = results["examples"][0][0]["trial"]["pole"]
    L_d = pole["L_d"] * 100
    L_c = pole["L_c"] * 100
    return [{"name": "fig03a_sway_Ld", "series": [create_series(pole["t"], L_d, "trace")]},
            {"name": "fig03b_sway_Lc", "series": [create_series(pole["t"], L_c, "trace")]},
            {"name": "fig03c_sway_top", "series": [create_series(L_d, L_c, "trace")]}]

def create_fig04_panels(results):
    """Maximum tolerated misalignment vs aperture (Fig. 4)."""
    aperture_run = results["theta_max_vs_aperture"]
    series = create_series(aperture_run["apertures"], aperture_run["theta_max"], "main_marker")
    return [{"name": "fig04_max_misalignment", "series": [series]}]

def create_fig05_panels(results):
    """Cross wind coherence time vs wind speed (Fig. 5), one curve per aperture."""
    wind_run = results["coherence_vs_wind_speed"]
    series = []
    for index, aperture in enumerate(wind_run["apertures"]):
        label = f"$D = {aperture['array_length'] * 100:g}$ cm"
        series.append(create_series(wind_run["wind_speeds"], aperture["coherence_c"], f"ap{index + 1}", label))
    return [{"name": "fig05_coherence_time", "series": series}]

def create_fig06_panels(results):
    """Scan time per grid step against the coherence time (a, b), and the time the EKF saves (c, d)."""
    names = {ALONG: ("fig06a_time_along", "fig06c_gain_along"), CROSS: ("fig06b_time_cross", "fig06d_gain_cross")}
    panels = []
    for dim in (ALONG, CROSS):
        time_series = []
        gain_series = []
        for example in results["examples"][0]:
            params = example["params"]
            trial = example["trial"]
            tag = get_grid_tag(params["angle_res"])
            time_without = calculate_processing_time(params, trial["estimates"]["multiplications_without_kalman"][dim]) * 1000
            time_with = calculate_processing_time(params, calculate_multiplications_with_kalman(trial, dim)) * 1000
            scans = np.arange(1, len(time_with) + 1)
            label = f"$\\Delta\\theta={params['angle_res']:g}^\\circ$"
            time_series.append(create_series(scans, time_with, f"w_{tag}", label))
            time_series.append(create_series(scans, time_without, f"wo_{tag}"))
            if tag != "d005":
                gain_series.append(create_series(scans, time_without - time_with, tag, label))
        coherence_ms = example["params"]["timing"]["coherence_time"] * 1000
        time_series.insert(0, create_series([1, len(scans)], [coherence_ms, coherence_ms], "coh"))
        panels.append({"name": names[dim][0], "series": time_series})
        panels.append({"name": names[dim][1], "series": gain_series})
    return panels

def create_doa_series(example, dim, window):
    """DOA over time in a time window: the EKF 95% CI band, the true angle, H-MUSIC alone and the EKF."""
    params = example["params"]
    trial = example["trial"]
    pole = trial["pole"]
    truth = [pole["theta_d"], pole["theta_c"]][dim]
    t = pole["t"]
    before = np.array(trial["estimates"]["before"][dim])[:len(truth)]
    after = np.squeeze(np.array(trial["estimates"]["after"][dim]))[:len(truth)]
    ci = np.array(example["score"]["ci_position"][dim])[:len(truth)]
    inside = (t >= window[0]) & (t <= window[1])
    return [create_series(t[inside], (after + ci)[inside], "ci_band", "95\\% CI", y_low = (after - ci)[inside]),
            create_series(t[inside], truth[inside], "true_angle", "True"),
            create_series(t[inside], before[inside], "wo_steps", "WO EKF"),
            create_series(t[inside], after[inside], "w_track", "W EKF")]

def create_fig07_panels(results):
    """Estimated DOA over time (Fig. 7): (a) cross wind, (b) along wind, in the templates' time window."""
    example = results["examples"][0][0]
    window = [1, 4]
    return [{"name": "fig07a_doa_cross", "series": create_doa_series(example, CROSS, window)},
            {"name": "fig07b_doa_along", "series": create_doa_series(example, ALONG, window)}]

def create_fig08_panels(results):
    """Multiplications per scan WO EKF (full grid) and W EKF (steered grid + EKF) (Fig. 8)."""
    trial = results["examples"][0][0]["trial"]
    panels = []
    for dim, name in ((ALONG, "fig08a_mult_along"), (CROSS, "fig08b_mult_cross")):
        without_kalman = np.array(trial["estimates"]["multiplications_without_kalman"][dim])
        with_kalman = calculate_multiplications_with_kalman(trial, dim)
        scans = np.arange(1, len(with_kalman) + 1)
        panels.append({"name": name, "series": [create_series(scans, without_kalman, "wo_line", "WO EKF"),
                                                create_series(scans, with_kalman, "w_line", "W EKF")]})
    return panels

def create_fig10_panels(results):
    """DOA over time on the coarse 0.8 deg grid (Fig. 10), cross wind (the along wind sway is too small to see next
    to the grid step), in the template's fixed y range (far off H-MUSIC jumps are cut at its edge)."""
    series = create_doa_series(results["examples"][0][0], CROSS, [1, 4])
    return [{"name": "fig10_doa_coarse_grid", "series": series}]

def create_rmse_series(results, dim):
    """RMSE vs the swept parameter: one WO EKF curve, and a W EKF curve per measurement variance."""
    x_values = results["params"]["sweep_values"]
    measurement_vars = results["params"]["measurement_vars"]
    reference = get_reference_var_index(measurement_vars)
    before = [summary["rmse_before"][dim] for summary in results["summaries"][reference]]
    series = [create_series(x_values, before, "wo", "WO EKF")]
    for var_index, measurement_var in enumerate(measurement_vars):
        after = [summary["rmse_after"][dim] for summary in results["summaries"][var_index]]
        series.append(create_series(x_values, after, get_variance_role(measurement_var), f"$\\sigma_r^2={measurement_var:g}$"))
    return series

def create_fig09_panels(results):
    """Along wind RMSE vs the H-MUSIC grid step (Fig. 9). H-MUSIC alone comes out flat over the grid steps (its
    noise is larger than the grid snapping), so the WO EKF curve is drawn as one horizontal line at its mean."""
    series = create_rmse_series(results, ALONG)
    series[0] = create_mean_line(series[0])
    return [{"name": "fig09_rmse_vs_grid", "series": series}]

def create_mean_line(curve):
    """Horizontal line over the whole x range of a curve, at the mean of its y values, without markers."""
    mean = float(np.mean(curve["y"]))
    x_range = [min(curve["x"]), max(curve["x"])]
    return create_series(x_range, [mean, mean], "wo_line", curve.get("label"))

def create_fig11_panels(results):
    """RMSE vs samples per RF chain (Fig. 11)."""
    return [{"name": "fig11a_rmse_vs_samples_along", "series": create_rmse_series(results, ALONG)},
            {"name": "fig11b_rmse_vs_samples_cross", "series": create_rmse_series(results, CROSS)}]

def create_fig12_panels(results):
    """Along wind RMSE vs the number of RF chains (Fig. 12)."""
    return [{"name": "fig12_rmse_vs_rf_chains", "series": create_rmse_series(results, ALONG)}]

def create_fig13_panels(results):
    """RMSE vs the DOA estimation rate (Fig. 13)."""
    return [{"name": "fig13a_rmse_vs_rate_along", "series": create_rmse_series(results, ALONG)},
            {"name": "fig13b_rmse_vs_rate_cross", "series": create_rmse_series(results, CROSS)}]

def calculate_outage_curve(summaries, key, dim, kernel, floor):
    """Outage probability per sweep point (fraction of scans in outage, averaged over the repeats), smoothed
    along the sweep by the kernel (the two edge points are kept as is). Zero is then drawn at the axis bottom
    (floor), since a log axis cannot show it."""
    outage = np.array([np.mean(summary[key][dim]) for summary in summaries])
    smoothed = np.copy(outage)
    half = len(kernel) // 2
    for point in range(half, len(outage) - half):
        smoothed[point] = np.sum(np.array(kernel) * outage[point - half : point + half + 1]) / np.sum(kernel)
    return [max(value, floor) for value in smoothed]

def create_outage_series(results, dim, floor, w_ekf_label, kernel = (1,)):
    """Outage probability vs the swept parameter: one WO EKF curve, and a W EKF curve per measurement variance."""
    x_values = results["params"]["sweep_values"]
    measurement_vars = results["params"]["measurement_vars"]
    reference = get_reference_var_index(measurement_vars)
    before = calculate_outage_curve(results["summaries"][reference], "link_outage_before", dim, kernel, floor)
    series = [create_series(x_values, before, "wo", "WO EKF")]
    for var_index, measurement_var in enumerate(measurement_vars):
        after = calculate_outage_curve(results["summaries"][var_index], "link_outage_after", dim, kernel, floor)
        series.append(create_series(x_values, after, get_variance_role(measurement_var), w_ekf_label.format(measurement_var)))
    return series

def create_fig14_panels(results):
    """Link outage probability vs the DOA estimation rate (Fig. 14), smoothed along the rate by a [1 2 1] / 4 kernel."""
    panels = []
    for dim, name in ((ALONG, "fig14a_outage_vs_rate_along"), (CROSS, "fig14b_outage_vs_rate_cross")):
        series = create_outage_series(results, dim, get_template_bottom(name), "$\\sigma_r^2={:g}$", kernel = (1, 2, 1))
        panels.append({"name": name, "series": series})
    return panels

def create_fig15_panels(results):
    """Link outage probability vs the average wind speed (Fig. 15)."""
    panels = []
    for dim, name in ((ALONG, "fig15a_outage_vs_wind_along"), (CROSS, "fig15b_outage_vs_wind_cross")):
        series = create_outage_series(results, dim, get_template_bottom(name), "W EKF, $\\sigma_r^2={:g}$")
        panels.append({"name": name, "series": series})
    return panels

def create_fig16_panels(results):
    """Absolute error probability per bin WO EKF and W EKF after the EKF lock time, with Delta theta_max (new
    figure). The bins span 0 to the template's x limit; larger errors (far off H-MUSIC jumps) still count in the
    total, so the bars add up to the share of scans inside the plot. Both panels share the bins and the axes."""
    example = results["examples"][0][0]
    params = example["params"]
    theta_max = params["theta_max"]
    errors = [calculate_abs_errors_after_lock(params, example["trial"], dim) for dim in (ALONG, CROSS)]
    edges = np.linspace(0, get_template_right("fig16a_error_hist_along"), params["error_histogram"]["bins"] + 1)
    probabilities = []
    for before, after in errors:
        probabilities.append((np.histogram(after, edges)[0] / len(after), np.histogram(before, edges)[0] / len(before)))
    top = 1.1 * max(max(np.max(w), np.max(wo)) for w, wo in probabilities)
    panels = []
    for (w_ekf, wo_ekf), name in zip(probabilities, ("fig16a_error_hist_along", "fig16b_error_hist_cross")):
        series = create_error_hist_series(edges, w_ekf, wo_ekf)
        series.append(create_series([theta_max, theta_max], [0, top], "threshold", "$\\Delta\\theta_{\\max}$"))
        panels.append({"name": name, "series": series, "format": {"ylim": [0, top]}})
    return panels

def create_error_hist_series(edges, w_ekf, wo_ekf):
    """The two histograms as light bars without a legend entry, and over them their folded Gaussian fits, which
    carry the legend."""
    w_fit_x, w_fit_y = fit_folded_gaussian(edges, w_ekf)
    wo_fit_x, wo_fit_y = fit_folded_gaussian(edges, wo_ekf)
    return [create_series(edges, w_ekf, "w_hist"),
            create_series(edges, wo_ekf, "wo_hist"),
            create_series(wo_fit_x, wo_fit_y, "wo_fit", "WO EKF"),
            create_series(w_fit_x, w_fit_y, "w_fit", "W EKF")]

def fit_folded_gaussian(edges, probabilities):
    """Smooth curve through a histogram of absolute errors: if the error is Gaussian N(mu, sigma), its absolute
    value has the folded Gaussian density. mu and sigma are fitted to the bar heights, and the curve keeps the bars'
    total, so it reads on the same probability per bin axis."""
    centers = (edges[:-1] + edges[1:]) / 2
    bin_width = edges[1] - edges[0]
    total = np.sum(probabilities)
    fine_x = np.linspace(edges[0], edges[-1], 200)

    def calculate_bar_heights(x, mu, sigma):
        density = calculate_folded_gaussian(x, mu, sigma)
        share_inside = np.sum(calculate_folded_gaussian(fine_x, mu, sigma)) * (fine_x[1] - fine_x[0])
        return total * bin_width * density / share_inside

    mean = np.sum(centers * probabilities) / total
    spread = np.sqrt(np.sum((centers - mean) ** 2 * probabilities) / total)
    (mu, sigma), _ = curve_fit(calculate_bar_heights, centers, probabilities, p0 = [0, spread],
                               bounds = ([0, bin_width / 4], [edges[-1], edges[-1]]))
    return fine_x, calculate_bar_heights(fine_x, mu, sigma)

def calculate_folded_gaussian(x, mu, sigma):
    """Density of |e| for e ~ N(mu, sigma): the Gaussian and its mirror image around zero, both kept on x >= 0."""
    scale = 1 / (sigma * np.sqrt(2 * np.pi))
    return scale * (np.exp(-(x - mu) ** 2 / (2 * sigma ** 2)) + np.exp(-(x + mu) ** 2 / (2 * sigma ** 2)))

# The panels of each paper figure (Fig. 16 is new: the error histogram, an alternative to Fig. 7)
FIG_PANELS = {
    3: create_fig03_panels,
    4: create_fig04_panels,
    5: create_fig05_panels,
    6: create_fig06_panels,
    7: create_fig07_panels,
    8: create_fig08_panels,
    9: create_fig09_panels,
    10: create_fig10_panels,
    11: create_fig11_panels,
    12: create_fig12_panels,
    13: create_fig13_panels,
    14: create_fig14_panels,
    15: create_fig15_panels,
    16: create_fig16_panels,
}
