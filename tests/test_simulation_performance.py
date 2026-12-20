"""Performance regression test for a small simulation."""

import math
import time

import pytest

from lifecourse.analysis.run_helpers import run_sim
from lifecourse.model.parameters import DISTRIBUTIONS, get_mean_params


@pytest.mark.slow
def test_simulation_performance():
    """Require finite simulation results within the existing time budget."""
    mean_params = get_mean_params(DISTRIBUTIONS)
    start_time = time.perf_counter()
    dc, dq = run_sim(
        mean_params, pop_size=1000, years=list(range(2020, 2025)), debug=False
    )
    elapsed_time = time.perf_counter() - start_time

    assert math.isfinite(dc), "dCost must be a finite number"
    assert math.isfinite(dq), "dQALY must be a finite number"
    if dq != 0:
        assert math.isfinite(dc / dq), "ICER must be finite"

    assert elapsed_time < 60, (
        f"Simulation took {elapsed_time:.2f}s, expected < 60s "
        "for 1000 population over 5 years"
    )
