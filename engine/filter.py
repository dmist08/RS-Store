import time
import math

class LowPassFilter:
    def __init__(self, alpha=0.0):
        self.__y = None
        self.__alpha = alpha

    def __call__(self, value, alpha=None):
        if alpha is not None:
            self.__alpha = alpha
        if self.__y is None:
            self.__y = value
        else:
            self.__y = self.__alpha * value + (1.0 - self.__alpha) * self.__y
        return self.__y

    def last_value(self):
        return self.__y


class OneEuroFilter:
    """
    An adaptive first-order low-pass filter that dynamically scales filtering
    based on signal velocity to eliminate jitter (high filtering at low speeds)
    and minimize lag (low filtering at high speeds). Perfect for HCI systems.
    """
    def __init__(self, min_cutoff=1.0, beta=0.007, d_cutoff=1.0):
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        
        self.x_filt = LowPassFilter()
        self.dx_filt = LowPassFilter()
        self.last_time = None

    def __call__(self, val):
        t = time.time()
        if self.last_time is None:
            self.last_time = t
            return val

        dt = t - self.last_time
        if dt <= 0.0:
            return self.x_filt.last_value() if self.x_filt.last_value() is not None else val

        # Calculate derivative of signal (velocity)
        prev_x = self.x_filt.last_value()
        dx = 0.0 if prev_x is None else (val - prev_x) / dt
        
        # Filter the derivative
        alpha_d = self._alpha(dt, self.d_cutoff)
        edx = self.dx_filt(dx, alpha_d)
        
        # Calculate adaptive cutoff frequency
        cutoff = self.min_cutoff + self.beta * abs(edx)
        
        # Filter target value
        alpha = self._alpha(dt, cutoff)
        result = self.x_filt(val, alpha)
        
        self.last_time = t
        return result

    def _alpha(self, dt, cutoff):
        tau = 1.0 / (2.0 * math.pi * cutoff)
        return 1.0 / (1.0 + tau / dt)
