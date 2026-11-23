# Paper figures guide

How to regenerate each figure of the paper "Wind-Induced Pole Sway Mitigation Using H-MUSIC and Extended Kalman
Filter for Backhaul Communication Links" with this code. For the code structure and the algorithm flow, see `README.md`.

## General

Every paper figure is made in two steps: the Python simulation saves the results, and MATLAB draws them in the
paper's style (the scripts in `figures_creator\`, made for the paper's figures).

```powershell
python main.py --fig 9     # run Fig 9, save its results, draw it with MATLAB
python main.py --draw 9    # only redraw Fig 9 from the saved results (no simulation)
python main.py --draw 5 7 9   # redraw several figures, one after the other
```

- **What `--fig N` does** (N = 3 to 16, numbered as in the paper; 16 is new, see below):
  1. runs the simulation from `config\figs_config\figNN.xml` (the baseline below plus that figure's changes);
  2. writes each panel of the figure as `outputs\figNN\data\<panel>.json`: the paper's formatting from
     `config\figs_config\panels\<panel>.json` (labels, limits, ticks, legend) with this run's results as the series;
  3. runs `matlab -batch "make_figures_from_dir(...)"` in `figures_creator\`, which draws every JSON into
     `outputs\figNN\matlab\<panel>.eps / .png / .fig` and checks each one (exact size, nothing clipped, legend
     covering no data).
- **Only the data:** `--fig N --no_plot` runs the simulation and writes `data\` but skips MATLAB (Claude uses it,
  since MATLAB hangs when Claude starts it); draw it later with `--draw N`.
- **Output folder:** `outputs\figNN` holds `parameters.md` (the config used), `data\` and `matlab\`. A new `--fig N`
  replaces the whole folder. Use `--fig` / `--draw` alone, without `--run`, `--save` or `--name`.
- **Changing a figure:** the run is in `figs_config\figNN.xml`; the look of one panel (labels, limits, ticks, legend
  place) is in `figs_config\panels\<panel>.json`; the look of all figures (sizes, fonts, colours, line styles per
  role) is in `figures_creator\figstyle.m`. After a look change, `--draw N` is enough: it first
  rewrites the saved panel JSON from the current templates (keeping the series).
- **Fixed axis limits:** the panel templates keep the paper's axis limits. When a result falls outside them, the run
  prints a warning; widen the limits in the panel template if needed.
- **Panel names:** `a` / `b` and `along` / `cross` are in the file names (along = theta_d, cross = theta_c). Note
  that some captions in the tex say (a) cross and (b) along while the files say the opposite (Figs 3, 11, 13).
- **Into the paper:** copy the `.eps` files of `outputs\figNN\matlab` into `PaperTex\figures`, then convert each one
  with `miktex-epstopdf --filter < <name>.eps > <name>-eps-converted-to.pdf`.
- **Exploring without MATLAB:** `python main.py --run music_kalman --save true` (or `coherence_time`) still runs the
  base configs with the quick matplotlib plots selected by their `<plots>` flags (`<run><plot_results>` for the
  coherence run). The `--fig` configs have all of these flags off.
- **The `music_kalman` sweeps:** `<sweep><name>` picks the x axis, and the list with that same name gives the x
  values. That list overrides the single value of the same name in `<simulation>` or `<array>`.
- **One curve per variance:** every W EKF curve in a sweep figure is one value of `<kalman><measurement_vars>`
  (0.2, 0.5 and 1 have a paper style). H-MUSIC alone does not depend on it, so the one WO EKF curve is taken from the
  sigma_r^2 = 0.5 run.
- **One trial figures** (3, 6, 7, 8, 10, 16) use `number_of_repeats` = 1, `measurement_vars` = 0.5 and a sweep with a
  single value (`<name>snr_db</name>`, `<snr_db>2</snr_db>`), except Fig 6, which sweeps the grid step.

### Baseline `music_kalman` config

This is the current baseline (after draft 4). Each figure below lists only the changes from it. The draft 4 configs
are kept in `config\draft_4_figs_config`.

**SNR fix (Nov 2026):** the simulated SNR used to be about 12 dB below `snr_db` (about −10 dB per element at
"2 dB"): the signal was not normalized (power 0.18), each burst was filtered from a zero FIR state so the first ~45
of 70 samples were nearly empty, and the noise power was 4 / SNR. Now the signal has unit power (the FIR transient is
dropped), and each element adds noise of power 1 / SNR, so an RF chain gets `ant_per_sub_array` / SNR. With the
correct SNR, 5 samples per RF chain (R from 5 frames x 5 = 25 columns, full rank) gives H-MUSIC alone about 0.35° and
the EKF about 0.16°. H-MUSIC alone floors at about 0.25° even with more samples (sway during the frames, phase errors).

**All M frames in one scan (Nov 2026, reviewer A3):** each scan now applies the M = `ant_per_sub_array` weight
configurations back to back (25 samples at 2 GHz plus the switching, well under 1 µs), all at that scan's true angle,
as Sec. IV-A of the paper says. Before, the frames came from M consecutive scans (~62 ms at 80 Hz), so each estimate
was up to 4 scans old, and the first M − 1 scans only filled the queue. Now every scan gives an estimate. All M frames carry
the same pilot samples and are stacked on top of each other, Z = W^H X, so R is the full coherent N x N matrix of
Eq. (12), as in Chuang et al. (Eq. 16, training symbols) (reviewer A2). Before, each frame was a new random burst
put on its own diagonal block, so R was block diagonal and MUSIC used about one frame out of M.

| Tag | Value | Note |
|---|---|---|
| `num_rf` / `ant_per_sub_array` / `total_antennas` | 5 / 5 / 25 | Table II of draft 4 says 6 / 6 / 36 |
| `duration_time` | 5 | s |
| `samples_for_R_calc` | 5 | per time frame, after the SNR fix (before it 70; draft 4: 100) |
| `R_creating_freq` | 80 | Hz |
| `angle_res` | 0.1 | deg |
| `snr_db` | 2 | |
| `number_of_repeats` | 10 | RMSE is the median over the repeats |
| `average_wind_speed` | 13 | m/s |
| `measurement_vars` | 0.2, 0.5, 1 | |
| `init_state` | 0, 0, 8 | theta, theta_dot, omega (theta_dot was 0.05 before Nov 2026; 0 as in Table II) |
| `init_var` | 20, 20, 2 | |
| `process_var` | 0.01, 0.01, 0.01 | |

**Pole sway amplitude (`<pole><synthesis_time>` = 200 s):** the sway is synthesized over 200 s and only the first
`duration_time` seconds are used. The pole resonance is only ~0.004 Hz wide, so a sway made directly over a short run
(frequency step 1 / duration) overstated it badly: about 5.5× at 5 s, 3.8× at 11 s, 1.8× at 50 s. All figures before
this fix (drafts 4 and 5 up to Nov 2026) have that larger sway. Now θ_c ≈ 0.35° rms at 13 m/s.

**Link distance `<pole><link_distance>` = 50 m** (Table I of draft 5 says 100 m). θ_d = atan(L_d / D_link), so at
100 m the corrected along-wind sway was only ~0.10° rms, inside Δθ_max all the time (no tracking needed). At 50 m
θ_d ≈ 0.21° rms (peaks ~0.5°), beyond Δθ_max ~13% of the time. θ_c = atan(L_c / H) does not depend on it.

**One pole realization per repeat:** repeat k uses pole seed `<seed>` + k, so the repeats average over different wind
realizations; the same k gives the same sway for every sweep point and σ_r². One trial figures use seed 0.

**The EKF Q differs from the draft 5 Table II, on purpose.** Draft 5 Table II says Q = 0.001·I (draft 6 is updated
to 0.01·I). With those values the EKF window (±2σ) becomes too narrow on coarse grids, and the filter loses
lock. The values above are the ones the original notebook used to make the paper's figures.

---

## Fig 3: Pole sway in time and top view

**What it shows:** one random realization of the wind driven pole sway. Panels (a) and (b) are the displacement L_d
and L_c in cm over 50 s. Panel (c) is the top view, L_c against L_d. The motion is quasi-sinusoidal, at about the
1 Hz natural frequency of the pole.

**Run:** one trial, `duration_time` = 50. Runtime is about a minute.
**Panels:** `fig03a_sway_Ld`, `fig03b_sway_Lc`, `fig03c_sway_top`.

## Fig 4: Maximum tolerated misalignment vs aperture

**What it shows:** Δθ_max = (1/2)·180λ/(πD) (Eq. 10) at 90 GHz, for apertures from 5 to 40 cm. A 1 ft array
tolerates only about 0.31°.

**Run:** `coherence_time` with only `run_theta_max_vs_aperture` on; range from `<theta_max_vs_aperture>`: start 0.05,
stop 0.4, count 15. Runtime is instant.
**Panel:** `fig04_max_misalignment`.

## Fig 5: Coherence time vs wind speed

**What it shows:** the beam coherence time, meaning the mean time until the cross-wind angle first moves more than
Δθ_max. It is plotted against the average wind speed, one curve per aperture D = 10, 20, 30 cm.

**Run:** `coherence_time` with only `run_coherence_vs_wind_speed` on: `number_of_repeats` = 100 (the paper says 500; 100 keeps the run short with the 200 s pole synthesis),
`<pole><link_distance>` = 50 (not used: the plot is cross wind only), `array_lengths` = 0.10, 0.20, 0.30. Runtime is about 30 s.
**Panel:** `fig05_coherence_time`.
- Known gap: the trend matches the paper, but the values come out about 5× longer. At 10 m/s and 30 cm we get about
  65 ms, while the paper says about 10 ms. Also, the moving average (`smoothing_window`) trims the low wind end of
  the curve.

## Fig 6: Scan time and EKF time saving

**What it shows:** (a, b) the estimated time of each H-MUSIC scan on one FPGA complex multiplier, W EKF (solid) and
WO EKF (dashed) per grid step, compared with the coherence time. (c, d) the time the EKF saves per scan.

**Run:** one 15 s trial per grid step: `<sweep><name>angle_res</name>` with `<angle_res>0.05, 0.1, 0.8</angle_res>`.
Timing constants are in `<timing>`: `multiplication_time` 2.21 ns and `coherence_time` 0.05 s (the worst case of the new Fig 5, ~45 ms at 30 m/s and
D = 30 cm; draft 5 used 10 ms). The coherence line is in the legend strip, and the y axis goes to 100 ms.
**Panels:** `fig06a_time_along`, `fig06b_time_cross`, `fig06c_gain_along`, `fig06d_gain_cross`, plus the legend strip
`fig06_legend`. As in the paper, (c, d) show only the 0.1° and 0.8° grids.

## Fig 7: Estimated DOA over time

**What it shows:** a single realization of the true angle, the H-MUSIC estimate alone (WO EKF, a staircase on the
grid), the EKF estimate (W EKF) and its 95% confidence band, for both axes, in the 1 to 4 s window. The paper
reports the along-wind RMSE going from 0.158° to 0.089°.

**Run:** one 5 s trial.
**Panels:** `fig07a_doa_cross`, `fig07b_doa_along`, plus the legend strip `fig07_legend`. The time window is the
template's `xlim`.

## Fig 8: Multiplications per scan

**What it shows:** the number of multiplications in each H-MUSIC scan. A full fixed grid scan (WO EKF) is constant,
at about 4.7×10^5. With the EKF window (W EKF), it drops to about 1×10^5 within roughly 10 scans.

**Run:** one 15 s trial at `angle_res` = 0.1.
**Panels:** `fig08a_mult_along`, `fig08b_mult_cross`.

## Fig 9: RMSE vs H-MUSIC grid resolution

**What it shows:** the along-wind RMSE against the grid step Δθ. Without the EKF the error grows with Δθ, because
every estimate snaps to the grid. The EKF can estimate between grid points, so it stays lower, until the grid gets so
coarse that it loses lock. σ_r² = 0.2 breaks first.

**Run:** the baseline, sweeping `<angle_res>0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2</angle_res>`
(a uniform 0.1 deg step). Runtime is about 7 min.
**Panel:** `fig09_rmse_vs_grid`. Curves that lose lock leave the frame at the top, as in the paper.

## Fig 10: DOA over time on a coarse grid

**What it shows:** the same kind of plot as Fig 7, but with Δθ = 0.8°, cross-wind (draft 5 shows along-wind). The H-MUSIC estimate jumps in
0.8° steps, while the EKF follows the smooth motion. The EKF cuts the RMSE by about 50%.

**Run:** the Fig 7 trial with `<simulation><angle_res>` = 0.8 (the single value sweep is `snr_db`).
**Panel:** `fig10_doa_coarse_grid` (θ_c, one column wide, y fixed at -3 to 3 deg, so far off H-MUSIC jumps are cut).

## Fig 11: RMSE vs samples per RF chain

**What it shows:** the RMSE against the number of samples used to estimate R.

**Run:** the baseline, sweeping `<samples_for_R_calc>1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20</samples_for_R_calc>`
(after the SNR fix). The y axis is linear, 0 to 1.2 deg, x 0 to 20.
**Panels:** `fig11a_rmse_vs_samples_along`, `fig11b_rmse_vs_samples_cross`, plus the legend strip `fig11_legend`.
- Note: in the code `samples_for_R_calc` counts samples per time frame, and one R uses `ant_per_sub_array` (5) frames.

## Fig 12: RMSE vs number of RF chains

**What it shows:** the along-wind RMSE against N_rf, with the 25 antennas per arm kept fixed (as far as they divide).
The RMSE drops as RF chains are added.

**Run:** the baseline, sweeping `<num_rf>8, 6, 5, 4, 3, 2, 1</num_rf>`. `ant_per_sub_array` is set automatically to
`25 // num_rf` (for num_rf = 8, 6, 4, 3, 2 that gives 24 antennas, not 25: 8 x 3 and 6 x 4), with
`number_of_repeats` = 20 for a smoother curve. Runtime is about 5 min.
**Panel:** `fig12_rmse_vs_rf_chains`.

## Fig 13: RMSE vs DOA estimation rate

**What it shows:** the RMSE against how often H-MUSIC runs. A higher rate means more EKF updates, so the error
drops. At low rates the cross-wind axis (the larger swing) is the first to lose lock.

**Run:** the baseline, sweeping `<R_creating_freq>50, 75, 100, 125, 150, 200</R_creating_freq>`. Runtime is about 3 min.
**Panels:** `fig13a_rmse_vs_rate_along`, `fig13b_rmse_vs_rate_cross`, plus the legend strip `fig13_legend`.

## Fig 14: Link outage probability vs DOA estimation rate

**What it shows:** the fraction of scans where the pointing error exceeds Δθ_max = 0.313°, with and without the
EKF. Outage drops as the rate goes up, and the cross-wind axis needs a higher rate.

**Run:** the baseline, sweeping `<R_creating_freq>50, 75, 100, ..., 175, 200</R_creating_freq>` (25 Hz step; cut at 200 Hz in Nov 2026, as Fig 13), with
`number_of_repeats` = 20 (the outage is the mean over the repeats). The threshold comes from
`<link_outage><aperture>` = 0.3048 m.
**Panels:** `fig14a_outage_vs_rate_along`, `fig14b_outage_vs_rate_cross`, plus the legend strip `fig14_legend`.
- Each curve is smoothed along the rate by a [1 2 1] / 4 kernel (the two edge points kept as is), when the data is written.
- An outage of zero cannot be drawn on the log axis, so it is drawn at the axis bottom (now 10^-4; with all M frames in one scan the EKF outage goes from ~1–2% at 50 Hz down to ~0.05–0.1%).

## Fig 15: Link outage probability vs wind speed (reduced settings)

**What it shows:** outage against the average wind speed, WO EKF and W EKF with σ_r² = 1.

**Run:** the baseline with `R_creating_freq` = 300, `measurement_vars` = 1, sweeping
`<average_wind_speed>1, 5, 10, 15, 20</average_wind_speed>`.
**Panels:** `fig15a_outage_vs_wind_along`, `fig15b_outage_vs_wind_cross`.
- **Why reduced:** the paper's run used a 6 x 6 array, Δθ = 0.1° (confirmed; drafts 4 and 5 wrongly said 10^-6°),
  1000 samples, a 500 Hz rate and 10^7 scans per wind speed, to show outage below 10^-6 (five nines). Its outage
  flags are in `fig_15_data_forbbid_to_delete_or_edit` (read only, never edit or delete); 10^7 scans per point can't
  be rerun here in reasonable time. With 10 repeats of 5 s, the smallest outage this run can measure is about 1 / 15000 (it is drawn
  at the axis bottom, 10^-7, when it is zero). Agree on other settings before making this run longer.

## Fig 16 (new, not in the paper): absolute error probability, an alternative to Fig 7

**What it shows:** for one trial, the probability of each absolute DOA error bin |θ̂ − θ| per scan, WO EKF (light
green outline) and W EKF (light orange bars), with Δθ_max marked. Over each histogram is its folded Gaussian fit
(the density of |e| for e ~ N(μ, σ), fitted to the bar heights), drawn bold, and only the fits are in the legend. The
first second is left out while the EKF locks. The area to the right of the Δθ_max line is the outage probability.

**Run:** the Fig 7 trial with `duration_time` = 11, and `<error_histogram>`: `skip_time` 1 s, `bins` 40, spread over 0 to
the template's x limit (1.2 deg). Far off H-MUSIC jumps beyond it are not drawn but still count in the total. Both panels
share the bins and the axes.
**Panels:** `fig16a_error_hist_along`, `fig16b_error_hist_cross`, plus the legend strip `fig16_legend`.
