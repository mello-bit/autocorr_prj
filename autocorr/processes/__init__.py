"""Реестр доступных процессов. Чтобы добавить новый, достаточно описать класс и вписать его сюда."""
from .continuous import (Freehand, NoisyOscillator, OrnsteinUhlenbeck, ShotNoise,
                         SinePlusNoise, WhiteNoise)
from .markov import AsymTelegraph, MultiWell, Telegraph
from .pulses import (ClusteredPulses, GammaPulses, PoissonPulses, QuasiPeriodicPulses,
                     UniformPulses)

PROCESSES = [cls() for cls in (
    PoissonPulses, GammaPulses, UniformPulses, QuasiPeriodicPulses, ClusteredPulses,
    Telegraph, AsymTelegraph, MultiWell,
    OrnsteinUhlenbeck, NoisyOscillator, ShotNoise,
    SinePlusNoise, WhiteNoise, Freehand,
)]
BY_NAME = {p.name: p for p in PROCESSES}
