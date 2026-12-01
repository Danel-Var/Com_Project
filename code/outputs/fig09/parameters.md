# Run parameters - music_kalman_algo

Date: 2026-11-23 22:05:15

## communication

| Parameter | Value |
|---|---|
| rf_freq | 90e9 |
| light_speed | 3e8 |
| bandwidth | 200e6 |

## array

| Parameter | Value |
|---|---|
| sample_freq | 2e9 |
| fir_taps | 101 |
| dist_between_ant_in_wavelengths | 0.5 |
| phase_shifter_bits | 8 |
| ant_per_sub_array | 5 |
| num_rf | 5 |
| total_antennas | 25 |
| random_phase_en | true |

## simulation

| Parameter | Value |
|---|---|
| number_of_dimensions | 2 |
| duration_time | 5 |
| samples_for_R_calc | 5 |
| R_creating_freq | 80 |
| angle_res | 0.1 |
| fixed_grid_start | -5 |
| fixed_grid_stop | 5 |
| snr_db | 2 |
| signal_count | 1 |
| number_of_repeats | 10 |

## pole

| Parameter | Value |
|---|---|
| average_wind_speed | 13 |
| swing_amplitude_factor | 1 |
| seed | 0 |
| synthesis_time | 200 |
| link_distance | 50 |
| height | 10 |
| mass | 5 |
| diameter | 0.5 |
| air_density | 1.22 |
| drag_coefficient | 0.5 |
| effective_area | 0.09 |
| natural_freq | 1 |
| damping_ratio | 0.002 |
| terrain_roughness | 2 |
| vortex_parameter | 0.2 |

## kalman

| Parameter | Value |
|---|---|
| apply_adaptive_kalman | true |
| measurement_vars | 0.2, 0.5, 1 |
| init_state | 0, 0, 8 |
| init_var | 20, 20, 2 |
| process_var | 0.01, 0.01, 0.01 |
| sigma_max | 45 |
| valid_angle_limit | 91 |

## link_outage

| Parameter | Value |
|---|---|
| aperture | 0.3048 |

## timing

| Parameter | Value |
|---|---|
| multiplication_time | 2.21e-9 |
| sample_time | 1e-9 |
| phase_shifter_update_time | 500e-9 |
| coherence_time | 0.05 |

## error_histogram

| Parameter | Value |
|---|---|
| skip_time | 1 |
| bins | 30 |

## sweep

| Parameter | Value |
|---|---|
| name | angle_res |
| samples_for_R_calc | 59, 60, 62, 63, 65, 70 |
| R_creating_freq | 50, 75, 100, 125, 150 |
| angle_res | 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2 |
| snr_db | 2 |
| num_rf | 5, 4, 3, 2, 1 |
| average_wind_speed | 1, 5, 8, 10, 13, 16, 20, 50 |

## plots

| Parameter | Value |
|---|---|
| plot_the_pole | false |
| plot_the_simulation | false |
| plot_error_histogram | false |
| plot_complexity | false |
| plot_the_rmse_vs_x | false |
| plot_the_link_outage | false |
| plot_position | false |
| plot_position_variance | false |
| plot_velocity | false |
| plot_velocity_variance | false |
| plot_omega | false |
| plot_omega_variance | false |
