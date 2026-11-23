
# =========================================
# Imports and defines
# =========================================

import numpy as np

# Multiplications of one update + predict step (build 9, prediction 54, gain 24, state 6, covariance 36),
# and of a step that skips the update and only predicts
EKF_STEP_MULTIPLICATIONS = 9 + 54 + 24 + 6 + 36
EKF_PREDICT_MULTIPLICATIONS = 54

# =========================================
# Classes and functions
# =========================================

class OscillatorEKF:
    """Extended Kalman filter for a harmonic oscillator angle, state [theta, theta_dot, omega].
    Model: theta' = theta + dt * theta_dot, theta_dot' = theta_dot - dt * omega^2 * theta, omega' = omega."""

    def __init__(self, init_state, init_var, measurement_var, process_var, dt, valid_angle_limit):
        self.x = np.array(init_state, dtype = float).reshape(3, 1)
        self.P = np.diag(init_var)
        self.R = np.array([[measurement_var]])
        self.Q = np.diag(process_var)
        self.H = np.array([[1, 0, 0]])
        self.I = np.eye(3)
        self.dt = dt
        self.valid_angle_limit = valid_angle_limit
        self.multiplications = []
        self.x_predict = None
        self.P_predict = None
        self.predict()

    def track(self, measured_angle):
        """One filter step: update with the measurement when it is a valid angle, otherwise only propagate."""
        if -self.valid_angle_limit < measured_angle < self.valid_angle_limit:
            self.update(measured_angle)
        else:
            self.skip_update()
        return self.x.flatten(), np.diag(self.P)

    def track_all(self, measured_angles):
        """Run track() over a whole measurement sequence; returns the states and variances per step."""
        states = []
        variances = []
        for measured_angle in measured_angles:
            state, variance = self.track(measured_angle)
            states.append(state)
            variances.append(variance)
        return np.array(states), np.array(variances)

    def update(self, measured_angle):
        """Kalman update (Joseph form covariance) followed by the next prediction."""
        K = self.P_predict @ self.H.T @ np.linalg.inv(self.H @ self.P_predict @ self.H.T + self.R)
        z = np.array([[measured_angle]])
        self.x = self.x_predict + K @ (z - self.H @ self.x_predict)
        joseph = self.I - K @ self.H
        self.P = joseph @ self.P_predict @ joseph.T + K @ self.R @ K.T
        self.predict()
        self.multiplications.append(EKF_STEP_MULTIPLICATIONS)

    def skip_update(self):
        """No valid measurement: accept the prediction as the estimate and predict again."""
        self.x = self.x_predict
        self.P = self.P_predict
        self.predict()
        self.multiplications.append(EKF_PREDICT_MULTIPLICATIONS)

    def predict(self):
        """Propagate the state through the non linear model and the covariance through its Jacobian F."""
        theta = self.x[0, 0]
        theta_dot = self.x[1, 0]
        omega = self.x[2, 0]
        F = np.array([[1, self.dt, 0],
                      [-(omega ** 2) * self.dt, 1, -2 * omega * theta * self.dt],
                      [0, 0, 1]])
        self.x_predict = np.array([[theta + self.dt * theta_dot],
                                   [theta_dot - self.dt * theta * omega ** 2],
                                   [omega]])
        self.P_predict = F @ self.P @ F.T + self.Q
