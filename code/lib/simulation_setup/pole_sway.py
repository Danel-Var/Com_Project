
# =========================================
# Imports and defines
# =========================================

import numpy as np

# =========================================
# Classes and functions
# =========================================

def simulate_pole_sway(pole_cfg, duration, sample_rate, wind_speed, seed):
    """Wind driven pole sway by the spectral representation method (Hur et al., mmWave backhaul).
    Returns the along wind (d) and cross wind (c) displacements, misalignment angles and their velocities.
    The sway is synthesized over a longer time (synthesis_time) and only its first `duration` seconds are kept:
    the pole resonance is only ~2 * zeta * f_n wide (0.004 Hz), so a short run's coarse 1 / duration frequency
    step would put the whole peak height into one wide bin and overstate the sway."""
    synthesis_time = max(duration, pole_cfg.get("synthesis_time", duration))
    t, f = create_time_and_frequency_grid(synthesis_time, sample_rate)
    force_d, force_c = calculate_wind_force_psd(pole_cfg, f, wind_speed)
    displacement_psd_d, displacement_psd_c = apply_pole_transfer_function(pole_cfg, f, force_d, force_c)
    rng = np.random.default_rng(seed)
    phases_d = rng.random(get_positive_bins_count(len(t))) * 2 * np.pi
    phases_c = rng.random(get_positive_bins_count(len(t))) * 2 * np.pi
    n_kept = int(duration * sample_rate)
    t = t[:n_kept]
    L_d = create_random_phase_realization(displacement_psd_d, phases_d, sample_rate)[:n_kept]
    L_c = create_random_phase_realization(displacement_psd_c, phases_c, sample_rate)[:n_kept]
    theta_d = np.degrees(np.arctan2(L_d, pole_cfg["link_distance"]))
    theta_c = np.degrees(np.arctan2(L_c, pole_cfg["height"]))
    return {
        "t": t,
        "L_d": L_d,
        "L_c": L_c,
        "theta_d": theta_d,
        "theta_c": theta_c,
        "freq_d": f[np.argmax(displacement_psd_d)],
        "freq_c": f[np.argmax(displacement_psd_c)],
        "velocity_d": calculate_angular_velocity(theta_d, 1.0 / sample_rate),
        "velocity_c": calculate_angular_velocity(theta_c, 1.0 / sample_rate),
    }

def create_time_and_frequency_grid(duration, sample_rate):
    """Time vector and the matching FFT frequency bins (0 .. Fs - df)."""
    n_samples = int(duration * sample_rate)
    t = np.arange(n_samples) / sample_rate
    f = np.arange(n_samples) * sample_rate / n_samples
    return t, f

def calculate_wind_force_psd(pole_cfg, f, wind_speed):
    """Force PSD on the pole along the wind (turbulence) and across it (turbulence + vortex shedding)."""
    air_density = pole_cfg["air_density"]
    drag_coefficient = pole_cfg["drag_coefficient"]
    effective_area = pole_cfg["effective_area"]
    height = pole_cfg["height"]
    terrain_roughness = pole_cfg["terrain_roughness"]
    diameter = pole_cfg["diameter"]
    vortex_parameter = pole_cfg["vortex_parameter"]

    kappa = 0.5 * air_density * drag_coefficient * effective_area
    friction_velocity = wind_speed / (2.5 * np.log(height / terrain_roughness))
    vortex_freq = vortex_parameter * wind_speed / diameter
    wind_psd_d = (500 * friction_velocity ** 2) / (np.pi * wind_speed) * (1.0 / (1.0 + 500 * f / (2 * np.pi * wind_speed))) ** (5.0 / 3.0)
    wind_psd_c = (75 * friction_velocity ** 2) / (2 * np.pi * wind_speed) * (1.0 / (1.0 + 95 * f / (2 * np.pi * wind_speed))) ** (5.0 / 3.0)

    vortex_ratio = np.divide(f, vortex_freq, out = np.zeros_like(f), where = vortex_freq != 0)
    vortex_psd = kappa ** 2 * 1.125 * np.sqrt(np.pi * vortex_ratio) * np.exp(-((1.0 - vortex_ratio) ** 2) / 0.18)

    force_d = (2 * kappa * wind_speed) ** 2 * wind_psd_d
    force_c = (kappa * wind_speed) ** 2 * wind_psd_c + vortex_psd
    return force_d, force_c

def apply_pole_transfer_function(pole_cfg, f, force_d, force_c):
    """Displacement PSD = |H|^2 * force PSD, with H the single degree of freedom pole response."""
    mass = pole_cfg["mass"]
    natural_freq = pole_cfg["natural_freq"]
    damping_ratio = pole_cfg["damping_ratio"]
    ratio = np.divide(f, natural_freq, out = np.zeros_like(f), where = natural_freq != 0)
    response = 1.0 / (4.0 * mass * np.pi ** 2 * natural_freq ** 2 * np.sqrt((1 - ratio ** 2) ** 2 + (2 * damping_ratio * ratio) ** 2))
    return np.abs(response) ** 2 * force_d, np.abs(response) ** 2 * force_c

def get_positive_bins_count(n_samples):
    """Number of non negative FFT bins (DC up to Nyquist)."""
    if n_samples % 2 == 0:
        return n_samples // 2 + 1
    return (n_samples + 1) // 2

def create_random_phase_realization(psd, phases, sample_rate):
    """Time signal with the given one sided PSD: random phase per bin, Hermitian spectrum, then real IFFT.
    The (N / 2) * sqrt(2 * S * df) amplitude makes each bin a cosine of amplitude sqrt(2 * S * df)."""
    n_samples = len(psd)
    n_positive = len(phases)
    delta_f = sample_rate / n_samples
    positive_spectrum = (n_samples / 2.0) * np.sqrt(2.0 * psd[:n_positive] * delta_f) * np.exp(1j * phases)
    spectrum = np.zeros(n_samples, dtype = complex)
    spectrum[:n_positive] = positive_spectrum
    if n_samples % 2 == 0:
        spectrum[n_positive:] = np.conj(positive_spectrum[1:-1][::-1])
    else:
        spectrum[n_positive:] = np.conj(positive_spectrum[1:][::-1])
    return np.real(np.fft.ifft(spectrum))

def calculate_angular_velocity(theta, dt):
    """Backward difference velocity [deg/s], zero at the first sample."""
    velocity = np.zeros_like(theta)
    for n in range(1, len(theta)):
        velocity[n] = (theta[n] - theta[n - 1]) / dt
    return velocity

def scale_pole_sway(pole, factor):
    """Scale the sway amplitude (angles and velocities); the sway frequencies are unchanged."""
    scaled = dict(pole)
    for key in ("theta_d", "theta_c", "velocity_d", "velocity_c"):
        scaled[key] = pole[key] * factor
    return scaled
