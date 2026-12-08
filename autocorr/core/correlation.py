"""Вычисление автокорреляционной функции (без зависимости от GUI)."""
import numpy as np


def compute_R(sig, maxlag, cyclic=False):
    """Обычная: R[k] = Σ x[t]·x[t+k] / (N−k).   Циклическая: R[k] = Σ x[t]·x[(t+k) mod N] / N."""
    N = len(sig)
    if cyclic:
        F = np.fft.rfft(sig)
        return np.fft.irfft(F * np.conj(F), N)[: maxlag + 1] / N
    n = 1 << (2 * N - 1).bit_length()
    F = np.fft.rfft(sig, n)
    c = np.fft.irfft(F * np.conj(F), n)[: maxlag + 1]
    
    return c / (N - np.arange(maxlag + 1))
