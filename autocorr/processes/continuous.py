"""Непрерывные (гауссовские и шумовые) процессы и «рисуемый» сигнал."""
import numpy as np

from ..core.base import Param, Process, Theory


class OrnsteinUhlenbeck(Process):
    name = "Орнштейн–Уленбек (экспоненц. память)"
    group = "Непрерывные процессы"
    params = (Param("theta", "время корреляции θ", 40.0, 0.5, 1e6),)
    physics = (
        "Простейший гауссовский процесс с памятью: dx = −x/θ·dt + шум. Это скорость броуновской "
        "частицы (уравнение Ланжевена), положение частицы в параболической яме при сильном "
        "трении, тепловое (джонсоновское) напряжение на RC-цепочке. "
        "R(τ) = σ²·exp(−τ/θ): память экспоненциально забывается, спектр — лоренциан."
    )

    def generate(self, N, p, rng):
        a = np.exp(-1.0 / p["theta"])
        noise = rng.standard_normal(N) * np.sqrt(1 - a * a)
        x = np.empty(N)
        x[0] = rng.standard_normal()
        for i in range(1, N):
            x[i] = a * x[i - 1] + noise[i]
        return x

    def theory(self, p):
        a = np.exp(-1.0 / p["theta"])
        return Theory(0.0, lambda tau: a ** tau)


class NoisyOscillator(Process):
    name = "Осциллятор с трением и шумом"
    group = "Непрерывные процессы"
    params = (
        Param("T", "период колебаний T", 60.0, 4.0, 1e6),
        Param("tc", "время затухания τc", 150.0, 1.0, 1e6),
    )
    physics = (
        "Броуновская частица в параболической яме при слабом трении (недодемпфированный режим): "
        "m·x'' = −kx − γ·x' + случайная сила. Тот же вид у LC-контура с тепловым шумом, "
        "кантилевера атомно-силового микроскопа, колебаний атомов, линии лазера. "
        "Сигнал колеблется с периодом T, но фаза постепенно «забывается» за время τc. "
        "R(τ) = exp(−τ/τc)·[cos ωτ + sin ωτ/(ωτc)] — затухающие колебания; "
        "чем больше τc/T, тем добротнее система и тем острее линия в спектре."
    )

    def _matrices(self, p):
        om = 2 * np.pi / p["T"]                 # частота затухающих колебаний
        g = 2.0 / p["tc"]                       # коэффициент трения
        om0sq = om ** 2 + g ** 2 / 4.0
        A = np.array([[0.0, 1.0], [-om0sq, -g]])
        lam, V = np.linalg.eig(A)
        Phi = (V @ np.diag(np.exp(lam)) @ np.linalg.inv(V)).real
        S = np.diag([1.0, om0sq])               # равновесная ковариация (x, v): ⟨x²⟩ = 1
        Qd = S - Phi @ S @ Phi.T
        w, U = np.linalg.eigh((Qd + Qd.T) / 2)
        L = U @ np.diag(np.sqrt(np.clip(w, 0, None)))
        return Phi, L, om0sq

    def generate(self, N, p, rng):
        Phi, L, om0sq = self._matrices(p)
        z = rng.standard_normal((N, 2)) @ L.T
        s = np.array([rng.standard_normal(), rng.standard_normal() * np.sqrt(om0sq)])
        x = np.empty(N)
        for i in range(N):
            x[i] = s[0]
            s = Phi @ s + z[i]
        return x

    def theory(self, p):
        om, tc = 2 * np.pi / p["T"], p["tc"]
        return Theory(0.0, lambda tau: np.exp(-tau / tc) * (np.cos(om * tau) + np.sin(om * tau) / (om * tc)))


class ShotNoise(Process):
    name = "Дробовой шум (импульсы с релаксацией)"
    group = "Непрерывные процессы"
    params = (
        Param("lam", "частота событий λ", 0.05, 0.0005, 50.0),
        Param("theta", "время релаксации θ", 20.0, 0.5, 1e6),
    )
    physics = (
        "Случайные независимые события (электроны, фотоны), каждое даёт отклик, спадающий как "
        "exp(−t/θ): ток в вакуумном диоде или фотодетекторе с конечным временем отклика, "
        "заряд на конденсаторе при случайной подзарядке. Теорема Кэмпбелла: среднее = λθ, "
        "дисперсия = λθ/2, R(τ) = дисперсия·exp(−τ/θ). При больших λθ шум становится гауссовским, "
        "при малых — виден как отдельные «всплески»."
    )

    def generate(self, N, p, rng):
        a = np.exp(-1.0 / p["theta"])
        n = rng.poisson(p["lam"], N + 1)
        x = np.empty(N)
        acc = rng.poisson(p["lam"] / (1 - a))     # приближённо стационарный старт
        for i in range(N):
            acc = a * acc + n[i + 1]
            x[i] = acc
        return x

    def theory(self, p):
        a = np.exp(-1.0 / p["theta"])
        lam = p["lam"]
        return Theory(lam / (1 - a), lambda tau: lam * a ** tau / (1 - a * a))


class SinePlusNoise(Process):
    name = "Синус + шум"
    group = "Шум и периодические сигналы"
    params = (
        Param("T", "период T", 50.0, 2.0, 1e6),
        Param("sigma", "амплитуда шума σ", 0.5, 0.0, 100.0),
    )
    physics = (
        "Периодический сигнал амплитуды 1 со случайной фазой, спрятанный в белом шуме: "
        "слабый гармонический сигнал на фоне тепловых шумов приёмника. "
        "Автокорреляция усредняет шум (он даёт только пик в нуле), а периодический "
        "сигнал сохраняется: R(τ) = ½·cos(2πτ/T) + σ²δ(τ). "
        "Так автокорреляция позволяет найти период, невидимый на глаз."
    )

    def generate(self, N, p, rng):
        t = np.arange(N)
        return np.sin(2 * np.pi * t / p["T"] + rng.uniform(0, 2 * np.pi)) + p["sigma"] * rng.standard_normal(N)

    def theory(self, p):
        s2, T = p["sigma"] ** 2, p["T"]
        return Theory(0.0, lambda tau: 0.5 * np.cos(2 * np.pi * tau / T) + s2 * (tau == 0))


class WhiteNoise(Process):
    name = "Белый шум"
    group = "Шум и периодические сигналы"
    physics = (
        "Значения в разные моменты времени независимы. Идеализация быстро меняющихся "
        "случайных сил: тепловой шум Ланжевена, дробовой шум на частотах ниже обратного "
        "времени отклика. R(τ) — один пик в нуле (дельта-функция), спектр плоский («белый»)."
    )

    def generate(self, N, p, rng):
        return rng.standard_normal(N)

    def theory(self, p):
        return Theory(0.0, lambda tau: (tau == 0).astype(float))


class Freehand(Process):
    name = "Нарисовать самому"
    group = "Рисование"
    drawable = True
    physics = (
        "Нарисуйте сигнал мышью или пальцем на верхнем графике (режим «Рисовать» включается "
        "автоматически). Нижние графики и R(τ) пересчитываются прямо во время рисования. "
        "Попробуйте: одиночный импульс, два импульса на расстоянии d (пик R на лаге d), "
        "периодическую последовательность, ступеньки."
    )

    def generate(self, N, p, rng):
        return np.zeros(N)
