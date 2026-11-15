# Copyright (C) 2026 Ben Elliston
#
# This file is free software; you can redistribute it and/or modify it
# under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3 of the License, or
# (at your option) any later version.

"""Load-related functions."""

import csv
from itertools import cycle, islice
from pathlib import Path

with Path.open("load_profile.csv") as trace:
    reader = csv.DictReader(trace)
    trace_data = [float(row["normalised_to_peak"]) for row in reader]
    # avoid computing this more than once
    trace_length = len(trace_data)

def minload(scale: float = 1) -> float:
    """Return the minimum load in the trace."""
    return min(trace_data) * scale

def maxload(scale: float = 1) -> float:
    """Return the maximum load in the trace."""
    return max(trace_data) * scale

def load_t(time_t: int, scale: float = 1) -> float:
    """Return load for a given time_t interval."""
    if not isinstance(time_t, int):
        raise TypeError
    if time_t < 0:
        raise ValueError(time_t)
    idx = time_t // 5
    return trace_data[idx % trace_length] * scale

def load_series(length: int, scale: float = 1) -> list[float]:
    """Return load series of a given length. May repeat."""
    newlist = list(islice(cycle(trace_data), length))
    return [x * scale for x in newlist]
