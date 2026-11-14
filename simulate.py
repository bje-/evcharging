# Copyright (C) 2026 Ben Elliston
#
# This file is free software; you can redistribute it and/or modify it
# under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3 of the License, or
# (at your option) any later version.

"""A simulation of different EVSE charging regimes."""

import datetime
import random
from zoneinfo import ZoneInfo

import matplotlib.pyplot as plt
from matplotlib import dates as mdates
from matplotlib.widgets import Slider
from scheduling import fcfs, longest_first, round_robin, shortest_first, uncontrolled
from vehicle import DAILY_ENERGY_MEAN, EVSE_POWER, Vehicle
import load

DEBUG = False
NUM_VEHICLES = 30
MAX_DEMAND_SCALE = 60
ADD_HEADROOM = 10

UTC=ZoneInfo("UTC")
START_TIME_DT = datetime.datetime(2026, 1, 1, 17, 0, 0, tzinfo=UTC)

def maxpower(scale: int, add_headroom: int, time_t: int) -> float:
    """Maximum power available in this interval."""
    demand_t = load.load_t(time_t) * scale
    headroom = load.maxload(scale) + add_headroom - demand_t
    assert headroom >= 0
    return headroom


def run(alg: str, nvehicles: int = NUM_VEHICLES, mean: float =
        DAILY_ENERGY_MEAN, evsepower: float = EVSE_POWER,
        add_headroom: int = ADD_HEADROOM, demand_scale: float = MAX_DEMAND_SCALE) -> None:
    """Run a specified scheduling algorithm."""
    ### SEED ###
    random.seed(42)

    if alg == "fcfs":
        func = fcfs
    elif alg == "shortest_first":
        func = shortest_first
    elif alg == "longest_first":
        func = longest_first
    elif alg == "uncontrolled":
        func = uncontrolled
    elif alg == "rr":
        func = round_robin
    else:
        raise ValueError

    vehicles = [Vehicle(ident, mean) for ident in range(nvehicles)]
    for vehicle in vehicles:
        vehicle.evse_power = evsepower

    if DEBUG:
        for v in vehicles:
            print(v)

    timesteps = load.trace_length * 2
    conn_limit = load.maxload() * demand_scale + add_headroom

    power_series = []
    t = 0
    while sum([v.energy for v in vehicles]) > 0:
        avail_power = maxpower(demand_scale, add_headroom, t)
        power = func(vehicles, avail_power, t)
        power_series.append(power)
        t += 5

    # make the power series timesteps long
    pad_entries = timesteps - len(power_series)
    power_series += [0] * pad_entries
    headroom = [conn_limit - h for h in load.load_series(timesteps, demand_scale)]
    x_tics = [START_TIME_DT + datetime.timedelta(minutes=5 * i) for i in range(timesteps)]

    line, = axes.plot(x_tics, [d for d in load.load_series(timesteps, demand_scale)], label='demand')
    line, = axes.plot(x_tics, headroom, label='headroom', linestyle=':', color='silver')
    line, = axes.plot(x_tics, power_series, label='charging')
    axes.legend()

    # label = alg if alg == "uncontrolled" else f"{alg} {demand_scale:.1f}kW"
    # line, = axes.plot(x_tics, power_series, label=label)

    axes.legend()
    return line

fig, axes = plt.subplots()
plt.subplots_adjust(bottom=0.30)
plt.ylabel("kW")
conn_limit = load.maxload(MAX_DEMAND_SCALE) + ADD_HEADROOM
axes.axhline(y=conn_limit, linestyle='--', label='conn. limit')

ax_evse_power = plt.axes([0.35, 0.18, 0.5, 0.05])
ax_max_demand = plt.axes([0.35, 0.14, 0.5, 0.05])
ax_add_headroom = plt.axes([0.35, 0.1, 0.5, 0.05])
ax_num_vehicles = plt.axes([0.35, 0.06, 0.5, 0.05])
ax_mean_kwh = plt.axes([0.35, 0.02, 0.5, 0.05])

slider_evse_power = Slider(ax=ax_evse_power, label="EVSE power (kW)",
                           valstep=0.1, valmin=1.4, valmax=22,
                           valinit=EVSE_POWER)

slider_max_demand = Slider(ax=ax_max_demand, label="Max. demand (kW)",
                       valstep=10, valmin=0, valmax=500,
                       valinit=MAX_DEMAND_SCALE)

slider_add_headroom = Slider(ax=ax_add_headroom, label="Add. headroom (kW)",
                             valstep=10, valmin=0, valmax=500,
                             valinit=ADD_HEADROOM)

slider_mean_kwh = Slider(ax=ax_mean_kwh, label="Mean charging (kWh)",
                         valstep=0.1, valmin=0, valmax=30,
                         valinit=12)

slider_num_vehicles = Slider(ax=ax_num_vehicles,
                             label="Number of vehicles",
                             valstep=5, valmin=5,
                             valmax=200, valinit=NUM_VEHICLES)

sliders = [slider_evse_power, slider_max_demand, slider_add_headroom,
           slider_mean_kwh, slider_num_vehicles]

date_form = mdates.DateFormatter("%H:%M")
axes.xaxis.set_major_formatter(date_form)
fig.autofmt_xdate()

# ruff: ignore[ARG001]
def update(val: int) -> None:
    """Update the plots as a slider has moved."""
    evsepower = slider_evse_power.val
    maxdemand = slider_max_demand.val
    add_headroom = slider_add_headroom.val
    nvehicles = slider_num_vehicles.val
    mean = slider_mean_kwh.val
    for line in axes.lines:
        line.remove()
    axes.axhline(y=maxdemand, linestyle='--')

    for alg in ["fcfs"]: #  ["uncontrolled", "fcfs", "shortest_first", "longest_first", "rr"]:
        run(alg, nvehicles, mean, evsepower, maxdemand, add_headroom)
    axes.relim()

for slider in sliders:
    slider.on_changed(update)

for alg in ["fcfs"]: # ["uncontrolled", "fcfs", "shortest_first", "longest_first", "rr"]:
    run(alg)
plt.show()
