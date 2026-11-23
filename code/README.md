# Pole sway tracking with hybrid H-MUSIC + EKF

A mmWave antenna on a pole sways in the wind, and the beam must keep pointing at the far end of the link.
The simulation estimates the misalignment angle every scan with **H-MUSIC** (MUSIC on a hybrid analog / digital array)
and tracks it with an **Extended Kalman Filter** (EKF, oscillator model). The EKF also narrows the next H-MUSIC scan
window, which cuts the computation. A second run computes the **beam coherence time**: how long the beam stays
aligned for a given wind speed and array size.

Two angles are tracked independently: `theta_d` (along the wind) and `theta_c` (across the wind), called "dims" in the code.

Ported from the Technion course project https://github.com/Danel-Var/Com_Project (`5.Hybrid/HYBRID_DOA.ipynb` and
`coherence_time_calc.py`). The logic is kept, with clear bugs fixed (SNR in dB, seeds, crashes).

## Code map

```
main.py                          entry point: picks the run (--run) and whether to save (--save), or a paper figure (--fig / --draw)
config/
  music_kalman_algo_parameters.xml   every parameter of the H-MUSIC + EKF run (units in comments)
  coherence_time_parameters.xml      every parameter of the coherence time run
  figs_config/figNN.xml              full config of each paper figure (Figs 3-15, and 16 = new error histogram), used by --fig
  figs_config/panels/<panel>.json    the paper's formatting of each panel (labels, limits, ticks, legend), without data
figures_creator/                 MATLAB scripts that draw the paper figures (make_figures_from_dir, make_panel, figstyle)
lib/
  figure_data.py                 --fig: results -> outputs/figNN/data/<panel>.json, then MATLAB -> outputs/figNN/matlab
  music_kalman_algo.py           run 1: sweep loops, repeats, summary, plots
  coherence_time.py              run 2: coherence time vs wind speed, theta_max vs aperture
  run_trial.py                   one pole realization tracked scan by scan
  simulation_setup/              the simulated world (outside the algorithms)
    pole_sway.py                 wind PSD -> pole response -> theta_d(t), theta_c(t)
    signal_source.py             band limited complex Gaussian baseband signal
    hybrid_array.py              analog weights (random 8 bit phases or DFT), received samples, noise
  estimation/                    the algorithms
    covariance.py                stack the time frames, R = X X^H / N
    h_music.py                   H-MUSIC spectrum and peak, multiplication count
    ekf.py                       class OscillatorEKF (the only class)
  grids.py                       angle scan grids: fixed, and EKF centered
  scoring.py                     RMSE, link outage, processing time
  plots.py                       all figures, in the paper's style (PAPER_STYLE dict, WO / W EKF series scheme)
  config_parser.py               XML -> dict of strings, typed helpers
  common_functions.py            steering vector, theta_max, parameters.md writer
outputs/<run>_<timestamp>/       only with --save: figures/ (png + eps) and parameters.md
outputs/figNN/                   --fig N: parameters.md, data/ (results as panel JSON), matlab/ (eps, png, fig)
```

## How to use

```
pip install -r requirements.txt
python main.py --run music_kalman --save true
python main.py --run coherence_time --save false
python main.py --fig 9
python main.py --draw 9
python main.py --draw 5 7 9
python main.py --fig 9 --no_plot
```

`--fig N` is used alone: it runs paper figure N from `config\figs_config\figNN.xml`, saves the results as one JSON
per panel in `outputs\figNN\data` (replacing that folder if it already exists), and draws them with MATLAB in the
paper's style into `outputs\figNN\matlab`. `--draw N` only redraws from the saved JSON, which is handy after a style
change. It needs MATLAB on the PATH. `CLAUDE.md` has the recipe of every figure.

```
python main.py --fig N
   │
   ▼
music_kalman_algo() / coherence_time()    run figs_config/figNN.xml, return the results
   │
   ▼
write_figure_data()                       panel template (paper formatting) + results -> data/<panel>.json
   │
   ▼
run_matlab_figures()                      matlab -batch make_figures_from_dir -> matlab/<panel>.eps / .png / .fig
```

Both arguments are required (no defaults). With `--save true` you can add `--name <folder>` to name the output folder
yourself (e.g. `--name fig09_rmse_vs_grid_res` gives `outputs\fig09_rmse_vs_grid_res_<timestamp>`); without it the
folder is named after the run. Everything else is in the run's XML config:
- `music_kalman`: `<sweep><name>` picks the swept parameter (samples_for_R_calc / R_creating_freq / angle_res /
  snr_db / num_rf / average_wind_speed), and `<plots>` turns each figure group on or off.
- `coherence_time`: `<run>` picks which of its two parts runs.

Figures open at the end of the run. With `--save true` they are also saved, without titles, for the report.

## Flow 1: H-MUSIC + EKF (`--run music_kalman`)

```
main.py -> music_kalman_algo()            xml_parser + read_parameters, apply_paper_style
   │
   ▼
for measurement_var, for sweep value, for repeat:
   │
   ▼
simulate_pole_sway()                      wind PSD * |H_pole|^2 -> random phase IFFT -> theta = atan(L / D)
   │
   ▼
for each scan (rate R_creating_freq):
   │
   ▼
create_baseband_signal()                  pilot s = FIR(white complex noise), one per scan
   │
   ▼
create_random_rf_weights()                W_rf = blockdiag(e^{j phase}), 8 bit phases (+ phase error), M = ant_per_sub_array times
   │
   ▼
receive_signal() + add_receiver_noise()   y = W_rf_noisy a(theta) s + n
   ▼
stack_time_frames()                       Z = vstack(frames) = W^H X (Eq. 12), W = vstack(W_rf of each frame)
   │
   ▼
calculate_covariance_matrix()             R = X X^H / N
   │
   ├──────────────────────────────┐
   ▼                              ▼
h_music() on fixed grid          h_music() on EKF grid           P(theta) = 1 / |E_n^H W a(theta)|^2, peak
   │  "before Kalman"             │
   │                              ▼
   │                     OscillatorEKF.track()                   x = [theta, theta_dot, omega], theta'' = -omega^2 theta
   │                              │
   │                              ▼
   │                     create_kalman_angle_grid()              next grid = predicted theta +- 2 sigma
   ▼                              ▼
score_trial()                             RMSE, outage = |theta - theta_hat| >= theta_max, 95% CI = 1.96 sigma
   │
   ▼
summarize_trials() -> report_sweep()      median RMSE, mean outage -> plots vs the swept parameter
```

## Flow 2: beam coherence time (`--run coherence_time`)

```
main.py -> coherence_time()               xml_parser, apply_paper_style
   │
   ▼
for aperture D:
   │
   ▼
calculate_ant_num()                       M = 2D / lambda   (antennas per axis, lambda/2 spacing, for the legend)
   │
   ▼
calculate_theta_max()                     theta_max = (1/2) * 180 lambda / (pi D)   (half the HPBW, paper Eq. 10)
   │
   ▼
for wind speed, for repeat (seed = repeat):
   │
   ▼
simulate_pole_sway()                      theta_d(t), theta_c(t)
   │
   ▼
find_beam_coherence_time()                first t with |theta(t) - theta(0)| >= theta_max
   │
   ▼
apply_moving_average() -> plot            mean over repeats, smoothed over wind speeds
```

The second part, `run_theta_max_vs_aperture()`, just plots theta_max(D) (paper Fig. 4).

## Algorithm notes (details are in the docstrings)

- **Hybrid array**: `num_rf` subarrays of `ant_per_sub_array` antennas each. Each RF chain sees only its own
  subarray, through analog phase shifters. One scan gives `num_rf` outputs. Stacking `ant_per_sub_array` scans, each
  with different random weights, gives a full rank view of all the antennas, which H-MUSIC needs.
- **H-MUSIC**: like MUSIC, but the steering vector goes through the known analog weights: `a_w = W a(theta)`, normalized.
  The estimator uses the ideal weights, while the received signal uses the noisy ones (phase shifter error).
- **EKF**: a harmonic oscillator, with the pole sway frequency `omega` as an unknown state. The measurement is the
  H-MUSIC angle. Out of range measurements (beyond `valid_angle_limit`) skip the update.
- **Complexity**: `h_music` returns a multiplication count (eigen ~4/3 n^3 plus a cost per scanned angle). The EKF grid is
  smaller than the fixed one, and that's the saving. `scoring.calculate_processing_time` turns the count into time
  and compares it with the coherence time.
- **Link outage**: the beam is lost when the pointing error reaches `theta_max` = half of the half power beam width
  of the full array (`<link_outage><aperture>`, 1 ft at 90 GHz gives 0.313 deg).
- **Known modeling choices, left as in the original**: the covariance is block diagonal (no cross frame terms) with
  `signal_count = 1`; the EKF grid has no minimum width; theta_c uses the pole height but theta_d uses the link distance D.
