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

import load
import matplotlib.pyplot as plt
from matplotlib import dates as mdates
from matplotlib import axes as mplaxes
from matplotlib.widgets import Slider
from scheduling import fcfs, longest_first, round_robin, shortest_first, uncontrolled
from vehicle import DAILY_ENERGY_MEAN, EVSE_POWER, Vehicle

DEBUG = False
NUM_VEHICLES = 30
MAX_DEMAND_SCALE = 60
ADD_HEADROOM = 10
TIMESTEPS = load.trace_length * 2

UTC=ZoneInfo("UTC")
START_TIME_DT = datetime.datetime(2026, 1, 1, 17, 0, 0, tzinfo=UTC)

def maxpower(scale: int, add_headroom: int, time_t: int) -> float:
    """Maximum power available in this interval."""
    demand_t = load.load_t(time_t) * scale
    headroom = load.maxload(scale) + add_headroom - demand_t
    if headroom < 0:
        raise ValueError(headroom)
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

    power_series = []
    t = 0
    while sum([v.energy for v in vehicles]) > 0:
        avail_power = maxpower(demand_scale, add_headroom, t)
        power = func(vehicles, avail_power, t)
        power_series.append(power)
        t += 5

    # make the power series timesteps long
    pad_entries = TIMESTEPS - len(power_series)
    power_series += [0] * pad_entries
    x_tics = [START_TIME_DT + datetime.timedelta(minutes=5 * i) for i in range(TIMESTEPS)]
    line, = axes.plot(x_tics, power_series, label=alg)
    axes.legend(loc="upper center", ncols=2)
    return line


def draw(axes: mplaxes._axes.Axes, maxdemand: int, add_headroom: int) -> None:
    """Draw the demand, headroom and connection limit curves."""
    axes.clear()
    x_tics = [START_TIME_DT + datetime.timedelta(minutes=5 * i) for i in range(TIMESTEPS)]
    conn_limit = load.maxload() * maxdemand + add_headroom
    headroom = [conn_limit - h for h in load.load_series(TIMESTEPS, maxdemand)]
    line, = axes.plot(x_tics, load.load_series(TIMESTEPS, maxdemand), label="demand")
    line, = axes.plot(x_tics, headroom, label="headroom", linestyle=":", color="silver")
    axes.axhline(y=conn_limit, linestyle="--", label="conn. limit")

fig, axes = plt.subplots()
plt.subplots_adjust(bottom=0.30)
plt.ylabel("kW")
draw(axes, MAX_DEMAND_SCALE, ADD_HEADROOM)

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

def update(val: int) -> None:
    """Update the plots as a slider has moved."""
    evsepower = slider_evse_power.val
    maxdemand = slider_max_demand.val
    add_headroom = slider_add_headroom.val
    nvehicles = slider_num_vehicles.val
    mean = slider_mean_kwh.val

    draw(axes, maxdemand, add_headroom)
    for alg in ["uncontrolled", "fcfs", "shortest_first", "rr"]:
        run(alg, nvehicles, mean, evsepower, add_headroom, maxdemand)

    # Recompute data limits, then rescale the view
    axes.relim()
    axes.autoscale_view()

for slider in sliders:
    slider.on_changed(update)

for alg in ["uncontrolled", "fcfs", "shortest_first", "rr"]:
    run(alg)

plt.show()
