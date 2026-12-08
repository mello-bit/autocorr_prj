"""Скачкообразные марковские процессы: частица в системе потенциальных ям.

Положение (номер ямы) меняется скачками; время пребывания в яме i — экспоненциальное
со средним m_i (формула Крамерса: m_i ∝ exp(ΔU_i / kT)). Сигнал равен «уровню» ямы.
"""
import numpy as np

from ..core.base import Param, Process, Theory


class MarkovJump(Process):
    group = "Скачки между ямами (марковские)"

    # --- описание цепи (переопределяется в подклассах) -----------------------
    def chain(self, p):
        """Возвращает (levels, mean_dwell, P): уровни, средние времена пребывания и матрицу
        вероятностей перехода P[i, j] при скачке из i (диагональ = 0)."""
        raise NotImplementedError

    # --- общая часть -----------------------------------------------------------
    @staticmethod
    def stationary(levels, dwell, P):
        n = len(levels)
        Q = P / dwell[:, None]
        Q[np.arange(n), np.arange(n)] = -1.0 / dwell
        A = Q.T.copy()
        A[-1, :] = 1.0
        b = np.zeros(n)
        b[-1] = 1.0
        return np.linalg.solve(A, b), Q

    def generate(self, N, p, rng):
        levels, dwell, P = self.chain(p)
        pi, _ = self.stationary(levels, dwell, P)
        n = len(levels)
        state = int(rng.choice(n, p=pi))
        # цепочка скачков; память экспоненциального распределения → старт стационарный
        times, states, t = [0.0], [state], 0.0
        while t < N:
            t += rng.exponential(dwell[state])
            state = int(rng.choice(n, p=P[state]))
            times.append(t)
            states.append(state)
        idx = np.searchsorted(np.array(times), np.arange(N), side="right") - 1
        return np.asarray(levels, dtype=float)[np.array(states)[idx]]

    def theory(self, p):
        levels, dwell, P = self.chain(p)
        levels = np.asarray(levels, dtype=float)
        pi, Q = self.stationary(levels, dwell, P)
        mean = float(pi @ levels)
        lam, V = np.linalg.eig(Q)
        Vinv = np.linalg.inv(V)
        c = ((pi * levels) @ V) * (Vinv @ levels)          # C(τ) + μ² = Σ_k c_k e^{λ_k τ}

        def cov(tau):
            r = (c[None, :] * np.exp(np.outer(tau, lam))).sum(axis=1).real
            return r - mean ** 2

        return Theory(mean, cov)


class Telegraph(MarkovJump):
    name = "Скачки: телеграфный сигнал ±1"
    params = (Param("m", "среднее время в яме m", 40.0, 1.0, 1e6),)
    physics = (
        "Частица в двойной яме с одинаковыми глубинами: скачки между двумя состояниями ±1 "
        "с равными средними временами пребывания m. Примеры: «телеграфный шум» в транзисторе "
        "и квантовой точке, перескоки молекулы между двумя конформациями, "
        "ионный канал, бистабильный оптический элемент. "
        "Автокорреляция — чистая экспонента R(τ) = exp(−2τ/m): время корреляции "
        "вдвое меньше m, так как «забыть» состояние можно и после двух скачков."
    )

    def chain(self, p):
        return [-1.0, 1.0], np.array([p["m"]] * 2), np.array([[0, 1.0], [1.0, 0]])


class AsymTelegraph(MarkovJump):
    name = "Скачки: две ямы разной глубины"
    params = (
        Param("m_low", "время в нижней яме", 80.0, 1.0, 1e6),
        Param("m_high", "время в верхней яме", 20.0, 1.0, 1e6),
    )
    physics = (
        "Частица в двойной яме с ямами разной глубины. Время пребывания определяется "
        "формулой Крамерса, m ∝ exp(U_барьера / kT), поэтому в глубокой яме частица сидит "
        "дольше. Доли времени в ямах пропорциональны m_нижн : m_верх "
        "(в равновесии это распределение Больцмана), разность глубин ΔU = kT·ln(m_нижн / m_верх). "
        "Состояния кодируются −1 (нижняя яма) и +1 (верхняя). Среднее ≠ 0, "
        "поэтому важна галочка «вычесть среднее». R(τ) — экспонента со временем "
        "корреляции 1/(1/m_нижн + 1/m_верх) = m_нижн·m_верх/(m_нижн + m_верх)."
    )

    def chain(self, p):
        return [-1.0, 1.0], np.array([p["m_low"], p["m_high"]]), np.array([[0, 1.0], [1.0, 0]])

    def info(self, p):
        ml, mh = p["m_low"], p["m_high"]
        return (f"ΔU = {np.log(ml / mh):.3g}·kT;  доли времени: нижняя {ml / (ml + mh):.3f}, "
                f"верхняя {mh / (ml + mh):.3f};  время корреляции {ml * mh / (ml + mh):.4g}")


class MultiWell(MarkovJump):
    name = "Скачки: K ям, соседние переходы"
    params = (
        Param("K", "число ям K", 4, 2, 10, integer=True),
        Param("m", "среднее время в яме m", 30.0, 1.0, 1e6),
        Param("p", "вероятность скачка вверх", 0.5, 0.0, 1.0),
    )
    physics = (
        "Частица в периодическом потенциале с K одинаковыми ямами (K = 4 — уровни −1.5, −0.5, "
        "0.5, 1.5). Из каждой ямы частица может перескочить только в соседнюю; у крайних ям "
        "сосед один. Вероятность скачка вверх p = 0.5 — потенциал без наклона; p ≠ 0.5 — "
        "«наклонённый» потенциал, частица дрейфует и накапливается у края. "
        "Модель: диффузия по узлам решётки, перескоки атома между ямами в кристалле, "
        "ионы в цепочке ловушек, многоуровневые системы. R(τ) — сумма нескольких экспонент "
        "(по числу ям: K−1 мод релаксации), самая медленная описывает диффузию от края к краю."
    )

    def chain(self, p):
        K = int(p["K"])
        up = p["p"]
        P = np.zeros((K, K))
        for i in range(K):
            if i == 0:
                P[i, 1] = 1.0
            elif i == K - 1:
                P[i, K - 2] = 1.0
            else:
                P[i, i + 1], P[i, i - 1] = up, 1.0 - up
        levels = np.arange(K) - (K - 1) / 2.0
        return levels, np.full(K, p["m"]), P

    def info(self, p):
        levels = self.chain(p)[0]
        return "уровни: " + ", ".join(f"{v:g}" for v in levels)
