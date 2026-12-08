"""Базовые классы: описание параметра, теоретической кривой и случайного процесса."""
from dataclasses import dataclass
from typing import Callable, Optional, Tuple

import numpy as np


@dataclass(frozen=True)
class Param:
    """Один числовой параметр процесса (рисуется в панели управления полем ввода)."""
    key: str
    label: str
    default: float
    lo: float
    hi: float
    integer: bool = False


@dataclass(frozen=True)
class Theory:
    """Точная теория для стационарного процесса: среднее и ковариация C(τ) при целых τ."""
    mean: float
    cov: Callable[[np.ndarray], np.ndarray]

    def curve(self, maxlag: int, center: bool, norm: bool) -> np.ndarray:
        lags = np.arange(maxlag + 1, dtype=float)
        r = np.asarray(self.cov(lags), dtype=float)
        if not center:
            r = r + self.mean ** 2
        if norm and abs(r[0]) > 1e-12:
            r = r / r[0]
        return r


class Process:
    """Случайный процесс x(t) на целочисленной сетке t = 0..N−1.

    Подкласс задаёт name/group/physics/params и реализует generate().
    Если известна точная автокорреляция — переопределяет theory().
    """
    name: str = ""
    group: str = ""
    physics: str = ""            # физическая интерпретация (показывается в панели и в справке)
    params: Tuple[Param, ...] = ()
    drawable: bool = False       # True — сигнал рисуется мышью

    def generate(self, N: int, p: dict, rng: np.random.Generator) -> np.ndarray:
        raise NotImplementedError

    def theory(self, p: dict) -> Optional[Theory]:
        return None

    def info(self, p: dict) -> str:
        """Короткая строка с производными величинами (обновляется при смене параметров)."""
        return ""

    def defaults(self) -> dict:        
        return {q.key: q.default for q in self.params}
