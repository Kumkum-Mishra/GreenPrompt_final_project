"""Energy accounting from Paper 1 and Paper 2. Pure functions, no I/O.

Energy of one request (joules, GPU board, net of idle):
    E = e0 + c_p*T_in + c_d*T_out + c_x*T_in*T_out
Energy per correct answer:
    E_correct = sum(E) / sum(correct) = E_request / accuracy
Prompt compression break-even (Paper 1):
    net saving S(L) = c_p*r*L - (a + b*L) - c_d*dT_out
    pays when L > L* = (a + c_d*dT_out) / (c_p*r - b), never if c_p*r <= b
Rebound (Paper 1):
    R = c_d*dT_out / (c_p*|dT_in|); R > 1 cancels the whole input saving
Agreement cascade break-even (Paper 2):
    q* = 1 - (E_s1 + E_s2) / E_L; a cascade saves energy only if q < q*
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

J_PER_WH = 3600.0


@dataclass(frozen=True)
class Coefficients:
    e0: float
    c_p: float
    c_d: float
    c_x: float

    @classmethod
    def from_registry(cls, coef: dict, which: int = 0) -> "Coefficients":
        """which: 0 = point estimate, 1 = lower CI bound, 2 = upper CI bound."""
        return cls(
            e0=float(coef["e0"][which]),
            c_p=float(coef["c_p"][which]),
            c_d=float(coef["c_d"][which]),
            c_x=float(coef["c_x"][which]),
        )


@dataclass(frozen=True)
class EnergyBreakdown:
    total_j: float
    low_j: float
    high_j: float
    fixed_j: float
    input_j: float
    output_j: float
    interaction_j: float
    in_calibrated_range: bool

    def as_dict(self) -> dict:
        return asdict(self)


def _raw(c: Coefficients, t_in: float, t_out: float) -> float:
    return c.e0 + c.c_p * t_in + c.c_d * t_out + c.c_x * t_in * t_out


def request_energy(
    coef: dict,
    t_in: float,
    t_out: float,
    calibrated_range: dict | None = None,
) -> EnergyBreakdown:
    """Energy of one request with a conservative coefficient interval.

    The interval combines all lower (upper) coefficient bounds, so it is wider
    than a joint prediction interval. Results are floored at 0 J because the
    fitted e0 can be negative and the model is not meant for tiny requests.
    """
    if t_in < 0 or t_out < 0:
        raise ValueError("Token counts must be non-negative.")
    point = Coefficients.from_registry(coef, 0)
    low = Coefficients.from_registry(coef, 1)
    high = Coefficients.from_registry(coef, 2)
    total = _raw(point, t_in, t_out)
    bounds = sorted([_raw(low, t_in, t_out), _raw(high, t_in, t_out)])
    in_range = True
    if calibrated_range:
        # Short prompts are fine: input tokens carry ~1-5% of the energy, so only
        # long inputs and output lengths outside the grid count as extrapolation.
        _, hi_in = calibrated_range["input_tokens"]
        lo_out, hi_out = calibrated_range["output_tokens"]
        in_range = (t_in <= hi_in * 1.25) and (lo_out * 0.5 <= t_out <= hi_out * 2)
    return EnergyBreakdown(
        total_j=max(total, 0.0),
        low_j=max(min(bounds[0], total), 0.0),
        high_j=max(bounds[1], total, 0.0),
        fixed_j=point.e0,
        input_j=point.c_p * t_in,
        output_j=point.c_d * t_out,
        interaction_j=point.c_x * t_in * t_out,
        in_calibrated_range=in_range,
    )


def energy_per_correct(energy_per_request_j: float, accuracy: float) -> float:
    if accuracy <= 0:
        return math.inf
    return energy_per_request_j / accuracy


def output_control_saving(coef: dict, t_in: float, t_out: float, new_t_out: float) -> float:
    """Joules saved per request when the answer shrinks from t_out to new_t_out."""
    c = Coefficients.from_registry(coef, 0)
    d_out = t_out - new_t_out
    return c.c_d * d_out + c.c_x * t_in * d_out


def compression_break_even(
    a_j: float,
    b_j_per_token: float,
    c_p: float,
    ratio_removed: float,
    c_d: float = 0.0,
    d_t_out: float = 0.0,
) -> float:
    """Compressible length L* above which compression saves energy (inf = never)."""
    margin = c_p * ratio_removed - b_j_per_token
    if margin <= 0:
        return math.inf
    return max((a_j + c_d * d_t_out) / margin, 0.0)


def compression_net_saving(
    length: float,
    a_j: float,
    b_j_per_token: float,
    c_p: float,
    ratio_removed: float,
    c_d: float = 0.0,
    d_t_out: float = 0.0,
) -> float:
    """Net joules saved by compressing `length` tokens (negative = costs energy)."""
    return c_p * ratio_removed * length - (a_j + b_j_per_token * length) - c_d * d_t_out


def rebound(c_d: float, d_t_out: float, c_p: float, d_t_in: float) -> float:
    if d_t_in == 0:
        return math.inf if d_t_out > 0 else 0.0
    return c_d * d_t_out / (c_p * abs(d_t_in))


def cascade_q_star(e_s1: float, e_s2: float, e_large: float) -> float:
    if e_large <= 0:
        raise ValueError("Energy of the large model must be positive.")
    return 1.0 - (e_s1 + e_s2) / e_large


def cascade_energy(e_s1: float, e_s2: float, e_large: float, q: float) -> float:
    return e_s1 + e_s2 + q * e_large


def to_wh(joules: float) -> float:
    return joules / J_PER_WH


def to_grams_co2e(joules: float, grid_g_per_kwh: float) -> float:
    return joules / 3.6e6 * grid_g_per_kwh
