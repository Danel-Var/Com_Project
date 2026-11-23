# Reviewer report: final_article_ver_4.tex (IEEE TWC)

*Wind-Induced Pole Sway Mitigation Using H-MUSIC and Extended Kalman Filter for Backhaul Communication Links*
Reviewed 26 Oct 2026 from the v4 source and compiled PDF (12 pages). `L###` = line in `final_article_ver_4.tex`. The figure data were checked against the plotted curves, and the key numbers were recomputed in Python.

---

## 0. Recommendation (as a TWC reviewer would write it)

**Major revision.** The idea is sound and relevant: a small L-shaped hybrid subarray, H-MUSIC, and an oscillator-model EKF that also narrows the search window. The paper reads much better than earlier versions.

Four things currently block acceptance:

1. **The physical sway model and the tracking simulations do not agree in magnitude** (C1, C2).
2. **At the nominal operating point, the system does not achieve an acceptable outage on the cross-wind axis** (C3).
3. **Several results depend on unexplained settings, and the statistics are thin** (C5–C8).
4. **The baselines and contributions are too weak for TWC** (C10).

Two concrete technical problems would probably also improve your numbers if fixed:

- the random weights are far from orthogonal (C4);
- only about 16 snapshots form a 36×36 covariance (C5).

---

## 1. Critical issues (must fix before submission)

### C1. Sway amplitudes are inconsistent across the paper

- **Fig. 3** shows L_d ≈ ±0.2 cm (std 0.16 cm) and L_c ≈ ±0.8 cm (std 0.61 cm) at 13 m/s.
  - Through Eq. (8), θ_d = arctan(0.2 cm / 100 m) ≈ **0.001°**.
  - Through Eq. (9), θ_c = arctan(0.8 cm / 10 m) ≈ **0.05°**.
  - Both are 6–300× smaller than Δθ_max = 0.31°. With Fig. 3 as drawn, **the link never goes into outage, even with no tracking at all.**
- **Figs. 7 and 10** show angles of ±1° (along) and ±2.5° (cross). Fig. 5 gives coherence times of tens of ms. Both require angles of order 1°, i.e. L_c ≈ 20–40 cm.
- I re-implemented Hur's Appendix A with your Table I parameters:

  | Wind | std L_d | std L_c | std θ_d | std θ_c |
  |---|---|---|---|---|
  | 13 m/s | 15.9 cm | 5.8 cm | 0.09° | 0.33° |
  | 20 m/s | 41 cm | 13 cm | 0.23° | 0.76° |

  This agrees with Figs. 5/7 in order of magnitude, **not with Fig. 3**. It also predicts **L_d > L_c**, while Fig. 3 shows the opposite. So either the Fig. 3 axis/units are wrong, or the panels are swapped, or Fig. 3 comes from a different run.

**Fix:**
- Check the units of the Fig. 3 data, then regenerate it.
- Better: plot Fig. 3 **in degrees** (θ_d(t), θ_c(t)) with horizontal lines at ±Δθ_max. This one change makes the whole problem visible at a glance.
- State the wind speed used for every simulation figure (13 m/s?).
- If the tracking simulations deliberately used a scaled (harsher) sway, say so explicitly ("stress test").

### C2. Coherence-time numbers in the text contradict Fig. 5

- **Fig. 5 data (D = 30 cm):**

  | Wind speed | Coherence time |
  |---|---|
  | 9.3 m/s | 53 ms |
  | 11.4 m/s | 38 ms |
  | 13.4 m/s | 30 ms |
  | 30 m/s | 9 ms |

- **L473** says "≈10 ms at 10 m/s for 1 ft". **L736** says "exceeds 10 ms … up to ≈11 m/s". The figure says ≈50 ms at 10 m/s, and above 10 ms up to ≈28 m/s.
- **Consequence for the story:** at 13 m/s the coherence time is ≈30 ms, so the nominal 80 Hz interval (12.5 ms) is shorter than the coherence time. The intro/Sec. IV argument that "the estimation interval exceeds the coherence time, so EKF prediction is required" is not supported at the nominal wind speed. It only holds above ≈28 m/s, or for the 500 Hz/2 ms high-availability case.
- Fig. 5's y-label says "Cross-wind coherence time", but the text never says it is cross-wind only.

**Fix:**
- Correct both sentences using the numbers above.
- Say "cross-wind" in the text and caption, or add the along-wind curve.
- Rephrase the motivation: the EKF is needed for **accuracy and outage** (C3), and to make **high update rates computationally feasible** (C11). Do not argue from interval > coherence time at 13 m/s.

### C3. At the nominal operating point, cross-wind outage is unacceptable

From your own figures at 80 Hz:

| Axis | Method | RMSE (Fig. 13) | Gaussian P(|e| > 0.31°) | Fig. 14 outage |
|---|---|---|---|---|
| along | WO | 0.22° | 0.16 | ≈0.1–0.2 |
| along | W EKF | 0.13° | 0.02 | ≈0.05 |
| cross | WO | 0.44° | 0.48 | ≈0.5 |
| cross | W EKF | 0.33° | 0.34 | ≈0.5 |

- With the EKF, cross-axis RMSE is **above** Δθ_max, so the link is in outage about a third to half of the time.
- In Fig. 11(b) (cross), W and WO are **identical** (≈0.6°) for ≥ 60 samples, so the EKF gives no gain there.
- The five-nines result (Fig. 15) uses a different point: 500 Hz, 1000 samples (10×), σ_r² = 1.
- A reviewer will conclude that the nominal design does not work and that the headline result comes from a separate, much more expensive configuration.

**Fix (pick one, ideally both):**
- (a) Improve the estimator (C4, C5, C8). These are cheap changes that should lower the cross-axis error substantially.
- (b) Redefine the nominal point as the one that meets a stated target, e.g. outage ≤ 10⁻³. Present 80 Hz as a "low-cost" point, and say honestly that it is insufficient on the cross axis at 13 m/s.

Add a summary table at the end of Sec. VI: RMSE, outage and compute time for W vs WO at (i) the nominal point and (ii) the high-availability point.

### C4. Random phase weights with N_ant = 6 are far from orthogonal

- L550: "When the columns of W are orthogonal, W^H W = N_ant I … random phase weights provide approximately orthogonal projections."
- This holds for long vectors, not for N_ant = 6. I simulated 2000 draws of 6 random unit-modulus vectors of length 6 (M = 6 configurations per subarray):
  - mean |w_iᴴw_j| / N_ant = **0.37**;
  - **median condition number of WᴴW ≈ 116** (90th percentile ≈ 790).
- So the noise term σ_n² WᴴW in Eq. (14) is strongly **coloured**, and the standard MUSIC noise-subspace assumption fails. This plausibly explains:
  - the sharp breakdown at low sample counts (Fig. 11);
  - the WO outliers in Fig. 15 (C6);
  - the cross-axis error floor.

**Fix (either one is a one-line change):**
- **Deterministic orthogonal weights.** Use a 6×6 DFT (or Hadamard) matrix: unit modulus, exactly orthogonal, WᴴW = N_ant I. Columns m = 1…6 of the DFT give w_k^(m).
- **Pre-whitening.** Replace R̂ by (WᴴW)^{-1/2} R̂ (WᴴW)^{-1/2} and ã(θ) by (WᴴW)^{-1/2} Wᴴ a(θ). This is equivalent to solving the generalized eigenproblem R̂ v = λ WᴴW v.

Re-run the simulations; I expect a clear accuracy gain.

### C5. Snapshot count T is never stated, and T < N

- L730: 100 samples per RF chain are spread over M = 6 configurations, so T = 100/6 ≈ **16 snapshots** for a **36×36** R̂. R̂ is rank-deficient (rank ≤ 16).
- MUSIC still works for one source, but a reviewer will ask about this.
- The "≥ 50 samples" threshold in Fig. 11 corresponds to T ≈ 8. That is the classic **MUSIC threshold (breakdown) effect**, and it should be explained as such.
- **Sampling is not expensive:** 1000 samples at 2 GHz take only 0.5 µs, which is negligible against 12.5 ms. Using only 100 samples looks arbitrary, and Fig. 15 shows 1000 samples transform the result.
- The real cost is forming R̂: **T·N² complex multiplications**.
  - T = 16 → 21 k mults (≈46 µs on one multiplier).
  - T = 167 (1000 samples) → 216 k mults (≈478 µs).
  - Sec. V ignores this term.

**Fix:**
- State T = (samples per RF chain)/M explicitly, in Sec. IV-A and Table II.
- Add the O(T N²) cost to Sec. V.
- Justify the nominal 100 samples, or raise it.
- Extend Fig. 11 beyond 80 samples: the nominal value of 100 is **not on the plot**. Go up to ≈1000.

### C6. Fig. 15 (the five-nines result) looks suspicious and is under-explained

- Both curves are **flat from 1 to 20 m/s**: WO ≈ 4–5×10⁻³, W ≈ 0.3–4×10⁻⁶.
  - At 1 m/s there is essentially no sway, yet H-MUSIC alone is in outage 0.5% of the time.
  - So the outages come from **estimator outliers, not sway**, which contradicts L1156 "both methods degrade as wind speed increases" (the figure shows no degradation).
- 10⁷ realizations at P ≈ 10⁻⁶ means only ≈ **3–40 outage events** per point. The 95% CI spans roughly a factor of 3, and the W-curve wiggles (4×10⁻⁷ to 4×10⁻⁶) are pure noise.
- It is not stated what a "realization" is (a time sample? an independent 5 s run?).
- σ_r² = 1 here, versus 0.5 nominal.

**Fix:**
- Define the realization.
- Add 95% CIs (Clopper–Pearson) or at least state the event counts.
- Explain the flat WO curve (outliers, likely made worse by C4).
- Fix the sentence about degradation with wind.
- Show the wind sweep **also at the nominal point**, so the reader sees where the design breaks.

### C7. Statistics and definitions are missing in the results section

The following are undefined:

- **RMSE:** over time and over runs? Which samples are included (measurement instants only, or continuous time including between updates)?
- **Number of Monte-Carlo runs** behind Figs. 9, 11, 12 and 13.
- **Duration of each run.**

Fig. 14 is computed from "5 s of simulated sway": 400 samples at 80 Hz, 1500 at 300 Hz. It cannot resolve 10⁻³, which is why the curves are non-monotonic. There is still a TODO in the source (L1132).

The same nominal point gives different values in different figures:

| Nominal point | Fig. 9 | Fig. 12 | Fig. 13 | Fig. 11 |
|---|---|---|---|---|
| along, WO | 0.167° | 0.167° | 0.22° (a) | — |
| cross | — | — | 0.44° (b) | ≈0.6° (b) |

**Fix:**
- Add a short "Evaluation methodology" paragraph: runs, duration, RMSE definition, outage definition, seeds.
- Use enough runs that the nominal point gives the same number in every figure, and mark it in each sweep (e.g. a star).
- Add CIs or shaded bands.
- Lengthen the Fig. 14 runs to ≥ 10⁴ samples per point.

### C8. Beam steering between measurements is claimed but not shown

- The abstract, intro and conclusion all say the EKF "predicts the DOA between consecutive measurements so the beam is continuously steered … relaxing the required estimation rate".
- None of the figures shows this. It is not stated whether the outage simulations **hold** the last estimate between measurements or **steer with the EKF prediction** at a finer rate.
- The rate dependence of WO in Fig. 13(b) (0.73 → 0.30° from 27 to 180 Hz) suggests that **hold (staleness) error** is a large part of the cross-axis error. The EKF prediction would remove exactly this error.

**Fix:**
- Simulate beam updates at, e.g., 1 kHz from x̂_{n+k|n} between 80 Hz measurements.
- Plot outage vs measurement rate for **WO-hold**, **W-hold** and **W-predict**.
- This single figure would prove the "relaxes the rate" claim and would probably make the cross-axis numbers acceptable at moderate rates.

### C9. Lock loss and divergence with the ±2σ window

- In Fig. 9, RMSE blows up for σ_r² = 0.2 at Δθ ≥ 0.85°, and for σ_r² = 0.5 at Δθ ≥ 1.1°.
- In Fig. 11, the EKF is worse than WO at low sample counts.
- **Mechanism:** if the filter becomes over-confident, σ_p shrinks and the true angle falls outside θ_p ± 2σ_p. H-MUSIC then returns a window-edge value, which reinforces the error, and the loop loses lock. With ±2σ (95.4%, not ">95%"), 4.6% of scans miss even when the filter is consistent, i.e. ≈3.6 misses per second at 80 Hz.
- There is no recovery mechanism in the paper.

**Fix:**
- Add a lock-loss detector and recovery step, e.g.:
  - a normalized innovation test (z_n − Hx̂)²/(HPHᵀ + σ_r²) > χ²₁(0.99);
  - **or** the pseudospectrum peak lying on the window edge;
  - then fall back to a full-grid scan and inflate P.
- Use ±3σ (99.7%) with a minimum window width (e.g. ≥ 5Δθ).
- In the text, explain the divergence in Fig. 9 with this mechanism, and the rule that σ_r² must not be smaller than the true H-MUSIC error variance (≈ RMSE_WO² + Δθ²/12).

### C10. Baselines, contributions and abstract

- The only comparison is "H-MUSIC alone". TWC reviewers will ask for:
  - (i) a **linear KF with a constant-velocity model**, which isolates the value of the oscillator model;
  - (ii) the **CRB** for the hybrid array, which shows how far the estimator is from optimal;
  - ideally (iii) the overhead of codebook/BRP tracking (Hur et al. / 802.11ay) at the same rate.
- There is still no explicit **contributions list** at the end of the intro.
- The abstract has **no numbers**. Add: RMSE reduction 25–45%, outage < 10⁻⁶ at 500 Hz, ≈0.1–1 ms per estimate.
- The abstract says "precise 2D tracking" and "highly stable connectivity". Tone this down to match the results.
- Related work on EKF/KF beam tracking in mmWave is missing. Check and cite, after verifying the details:
  - Va, Vikalo & Heath, GlobalSIP 2016;
  - Zhang, Guo & Fan, ICC 2016;
  - Jayaprakasam et al., IEEE Commun. Lett. 2017;
  - Lim et al., "Beam tracking under highly nonlinear mobile mmWave channels", IEEE Commun. Lett. 2019.

### C11. Complexity section contradicts its own figures

- L732 says the eigendecomposition (62 k mults, 137 µs) dominates. But:
  - Fig. 8 shows **4.5×10⁵** multiplications per full search, about 7× the eigendecomposition;
  - Fig. 6 shows full scans of **1–2 ms**, about 10× the 137 µs figure.
- So the **grid search dominates**, and that is exactly what the EKF window reduces. Say so; it strengthens your argument.
- 4/3 N³ is the tridiagonal-reduction count in real flops. A full Hermitian eigendecomposition with eigenvectors costs about 9N³. State that 137 µs is a **lower bound**.
- **Single-source shortcut (worth adding):**
  - E_nE_nᴴ = I − e₁e₁ᴴ, so P(θ) = 1 / (‖ã‖² − |e₁ᴴã|²).
  - With orthogonal W (C4), ‖ã‖² is constant, so the search costs **O(N) per angle** instead of O(N²).
  - Only the principal eigenvector is needed (power iteration, O(N²) per iteration).
- **L732 last sentence** ("because the interval … can exceed the coherence time, a Kalman filter is necessary to reduce the number of required scans") is confusing: the EKF does not reduce the number of scans. Delete it or rephrase.
- **L736** "This timing margin, effectively maintained through the EKF, validates …": at 80 Hz the margin exists even without the EKF (1–2 ms ≪ 12.5 ms). The strong argument is at **500 Hz (2 ms budget)**. There, a full fine-grid scan (≈2 ms at 0.05°, plus R̂ formation) does **not** fit, while the EKF-windowed scan (≈0.3 ms) does. Rewrite around that.

### C12. Outage is evaluated per axis

The beam is 2D, so a link is in outage when the **joint** misalignment exceeds the tolerance, e.g. √(e_d² + e_c²) > Δθ_max. Per-axis outage under-estimates it.

**Fix:** report joint outage, or state and justify the per-axis definition (for example, by also reporting P(e_d or e_c outside)).

---

## 2. Math check (equation by equation)

| Eq. | Status | Note / fix |
|---|---|---|
| (1)–(4) | ✓ | In (2), n_k(t) is the combined noise w_kᴴ n_(k); its variance is N_ant σ². One sentence makes the link to (3) explicit. |
| (5) | ✓ | k = 4π² m f_n² (static stiffness). Matches Hur App. A. |
| (6)–(7) | ✓ | Matches Hur. |
| (8) | ✓ | Hur Eq. (21) with ΔL_c neglected; D_link = 100 m vs Hur's 50 m (stated). |
| (9) | ⚠ | Own extension. Assumes **rigid rotation** about the base. For a flexural cantilever, the tip slope is ≈1.4–1.5 L_c/H, so this underestimates θ_c. State the assumption. |
| (10) | ✓ / ⚠ | 0.313° ✓. The exact uniform-aperture HPBW is 0.886λ/D, giving 0.278°. Hur uses θ_max = 0.3578·θ_BW (two-sided 3 dB loss). Your threshold is more lenient. State the outage criterion explicitly ("one-sided 3 dB gain loss"). |
| (11)–(13) | ✓ | State T = samples/M ≈ 16 (C5). |
| (14) | ✓ / ✗ assumption | The equation is correct, but the orthogonality assumption fails for random 6-element weights (C4). |
| (15) | ✓ | Single-source shortcut in C11. |
| (16) | ⚠ wording | Not a "small-angle" model: the pole is a linear spring–mass–damper, so (16) is exact in that sense. Damping is neglected because ζ = 0.002 (e^{−ζω_n t} ≈ 1 over a prediction). Replace "Under the small-angle assumption" with that justification. Rename the label `eq:pendulum_model` (cosmetic). |
| (17) | typo | `\mathbf{x_{n}}` makes the subscript bold. Use `\mathbf{x}_n`. |
| (18)–(20) | ✓ | Forward Euler has |λ| = √(1+(ωΔt)²) = 1.0031 per step, i.e. +28%/s amplitude growth in open-loop prediction. Harmless with 80 Hz updates. For prediction between measurements (C8), use the exact rotation: θ⁺ = θ cos ωΔt + (θ̇/ω) sin ωΔt; θ̇⁺ = −ωθ sin ωΔt + θ̇ cos ωΔt. |
| (21)–(23) | ✓ | |
| (24) | ✓ | Entries correct (∂θ̇/∂ω = −2Δt ω θ). Cosmetic: write the entries without time index, since L669 says F_J is evaluated at x̂_{n,n}. |
| (25)–(29) | ✓ | Standard EKF with Joseph-form covariance. |
| Q | ⚠ | "0.001 I" mixes units (deg², (deg/s)², (rad/s)²). Give per-state values. When the rate changes (Fig. 13), say whether Q is scaled with Δt. If not, a higher rate implies more process noise per second. |
| ±2σ | ⚠ | 95.4%, not "more than 95%" (see C9). |
| Sec. V | ⚠ | 62,208 and 137 µs ✓ arithmetically. Missing terms: R̂ formation O(T N²) and search O(N² per angle) (C5, C11). |
| Fig. 12 | ✗ | M = N/N_rf must be an integer. N = 36 with N_rf = 5 gives M = 7.2. Explain how N_rf = 5 was simulated (unequal subarrays?). Also, with fixed samples per chain, fewer RF chains mean fewer snapshots (T = 100·N_rf/36), so the sweep conflates two effects. Say so. |

---

## 3. Are the results good enough? (honest assessment)

**What works:**

- On the along-wind axis, the EKF clearly helps:
  - ≈40% lower RMSE at 80 Hz;
  - outage falls with rate only with the EKF. WO stays flat at ≈0.1 from 50 to 300 Hz, because WO error is per-estimate noise that a faster rate cannot remove.
- The window feedback roughly halves to quarters the search cost (Figs. 6, 8).

**What will not convince a reviewer:**

1. The cross-wind axis at nominal settings is above tolerance even with the EKF (C3), and in Fig. 11(b) the EKF gives no gain.
2. The good-looking result (Fig. 15) uses 10× more samples and 6× the rate, has no wind dependence, and has very few outage events (C6).
3. The prediction-between-measurements claim, the core argument, is not demonstrated (C8).
4. The improvements are modest (25–45%), and the only baseline is the weakest one (C10).
5. Fig. 3 contradicts everything else (C1).

**How to make them better:** do C4, C5, C8 and C9 first; they are cheap.
- Orthogonal weights (or whitening) plus more samples should lower both W and WO errors.
- Predicted steering should remove the staleness part of the cross-axis error.
- A lock-loss guard removes the divergence branches.
- Then re-run Figs. 9–15 once, with enough runs.

---

## 4. How to present the results section (suggested structure)

1. **Evaluation methodology (new, ½ column).** Cover:
   - wind speed and sway realizations;
   - number of runs and duration;
   - RMSE definition, including whether the time between measurements is counted;
   - outage definition (per axis or joint);
   - what is held fixed in every sweep;
   - a table of the nominal point and the high-availability point.
2. **Problem severity:** Fig. 3 in degrees with ±Δθ_max, plus Fig. 5. One sentence: "at 13 m/s the cross-wind misalignment exceeds Δθ_max X% of the time without tracking".
3. **Tracking example (Fig. 7).** Add the ±2σ band (already drawn but not explained) and the ±Δθ_max band. Optionally add an error-vs-time subplot. Use the same naming as all other figures ("WO EKF", "W EKF") and redraw it in the new style.
4. **Accuracy vs design parameters (Figs. 9, 11, 12, 13).**
   - Show **both axes** in each, or explain why only along-wind is shown.
   - Mark the nominal point.
   - For each figure, add one sentence of **why**, not only what:
     - Fig. 11: MUSIC threshold effect at T ≈ 8.
     - Fig. 9: quantization error grows as Δθ/√12 and EKF interpolation between grid points. Divergence once σ_r² falls below the true measurement variance (window lock loss, C9).
     - Fig. 12: more RF chains mean more snapshots per R̂ and less reliance on the quasi-static stacking.
     - Fig. 13: WO improves with rate only through reduced staleness; the EKF also averages noise.
5. **Outage, the metric that matters (Figs. 14, 15).**
   - Add horizontal target lines (10⁻², 10⁻³, 10⁻⁵).
   - Read off the **required rate** for each method: e.g. "to reach 10⁻², WO cannot at any rate ≤ 300 Hz, while the EKF needs ≈150 Hz". This is the clearest way to show "relaxes the estimation rate".
   - Show the wind sweep at the nominal point too, with CIs.
6. **Complexity vs budget (Figs. 6, 8).** Plot time per estimate against the update interval at both 80 Hz (12.5 ms) and 500 Hz (2 ms) to show where the EKF becomes necessary.
7. **Summary table:** RMSE / outage / time for WO vs W at both operating points. Reviewers love one table that carries the paper's claims.

A TWC-specific suggestion: also report a link-level metric, e.g. average beamforming-gain loss (dB) or outage-induced throughput loss vs wind speed. It connects the angle numbers to communications.

---

## 5. Consistency and presentation issues

- **Swapped panel captions.** The panels (and file names) are (a) along/L_d, (b) cross/L_c, but these captions say "(a) cross, (b) along":
  - Fig. 3 (L431)
  - Fig. 7 (L943)
  - Fig. 11 (L1060)
  - Fig. 13 (L1121)

  Figs. 6, 8, 14 and 15 say "(a) along". Make them all "(a) along-wind, (b) cross-wind". The `\label` names are also swapped (e.g. `fig:PoleSwayLc` on the L_d panel).
- **Figs. 7 and 10** are still the old raster images, with small fonts and "WO Kalman (H-MUSIC)/W Kalman" naming. Regenerate them from the `.mat` data in the new style. Fig. 10 is at 0.8\linewidth.
- **Fig. 6:** the legend lists Δθ = 0.05°, but panels (c)/(d) only show two curves. L736 says "Δθ = 0.8" without the degree sign.
- **Fig. 11** x-axis stops at 80, while the nominal value is 100 samples (C5).
- **Figs. 9 and 12** show along-wind only; say why.
- **Wording fixes:**
  - L1022 "At lower sampling rates" → "With fewer samples".
  - L499 "the frequency of required DOA estimations is significantly reduced" → "the search grid per estimate is reduced, and the EKF prediction steers the beam between estimates".
- **Sec. IV-B-2 "Non linearity" (L598–608)** is tutorial-style (the linear-regression analogy). TWC reviewers will want it cut to 2–3 sentences: "The measurement is linear (H = [1 0 0]); the dynamics are not, because of the ω²θ term; hence an EKF with Jacobian (24)."
- **Front matter:**
  - keywords "Pole sway,quazi-sinusiodal" → "pole sway, quasi-sinusoidal";
  - no affiliations, no `\thanks{}` (corresponding author, funding);
  - "Emanuel Cohen" → "Emanuel~Cohen".
- **Leftovers:** TODO comment (L1132); large commented blocks (harmless, but clean them before arXiv).
- **Frequency band:** L919 "E-band backhaul systems". 90 GHz is W-band (E-band is 71–76/81–86 GHz); the ADC justification can stay, but avoid calling the system E-band.
- **Preamble:**
  - duplicate packages (`array`, `textcomp`, `placeins`, `float`, `stfloats`, `balance`);
  - `subcaption` with IEEEtran gives a warning, which is acceptable;
  - the Fig. 6 and Fig. 14 legends are PNG; use vector (EPS/PDF) for consistency.

---

## 6. References

- **Weak or irrelevant for a TWC paper:**
  - [5] (5G ML survey) is cited for misalignment outage;
  - [20] Buonomo (circuit oscillators) is cited for pole motion;
  - [24] (IJRET).

  Replace them with structural-dynamics or wind-engineering sources (Simiu & Scanlan, as Hur does) and backhaul-specific sources.
- **Incomplete:** [23] Chen & Liu ("03 2011", no venue; it is ICIST 2011, so use @inproceedings).
- **Grey literature:** [3] master's thesis, [6] blog, [8] licentiate, [30]/[31] product pages. Acceptable in small numbers, but pair [17] Becker (web book) with a standard EKF text (Simon 2006, or Bar-Shalom et al. 2001).
- **Missing:** EKF/KF beam-tracking work (C10) and the H-MUSIC CRB, if one is available.

---

## 7. Priority plan

1. **C1, C2:** fix the Fig. 3 scale and the coherence numbers. This is a quick check of code and text.
2. **C4, C5, C9:** orthogonal/whitened weights, more samples, lock-loss guard. Then re-run.
3. **C8:** predicted steering between measurements. A new figure for outage vs rate.
4. **C6, C7:** methodology paragraph, CIs, consistent nominal point. Regenerate Figs. 9–15 once.
5. **C10:** CV-KF baseline (easy) and CRB (medium); contributions list; abstract numbers.
6. **C11, C12** and Sections 5–6: text and figure cleanup.
