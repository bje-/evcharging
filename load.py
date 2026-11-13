# Copyright (C) 2026 Ben Elliston
#
# This file is free software; you can redistribute it and/or modify it
# under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3 of the License, or
# (at your option) any later version.

import csv

with open('load_profile.csv', mode='r') as trace:
    reader = csv.DictReader(trace)
    trace_data = [float(row['normalised_to_peak']) for row in reader]
    # avoid computing this more than once
    trace_length = len(trace_data)

def minload():
    """Return the minimum load in the trace."""
    return min(trace_data)

def maxload():
    """Return the maximum load in the trace."""
    return max(trace_data)

def load_t(time_t):
    """Return load for a given time_t interval."""
    assert isinstance(time_t, int)
    assert time_t >= 0
    return trace_data[time_t % trace_length]
