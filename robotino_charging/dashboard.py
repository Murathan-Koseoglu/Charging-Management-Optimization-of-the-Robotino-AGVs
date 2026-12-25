"""Live dashboard for the fleet simulation.

    python -m robotino_charging.dashboard
"""
import argparse

import plotly.graph_objects as go
from dash import Dash, Input, Output, dcc, html

from . import config
from .simulation import FleetSimulation

WORKING, CHARGING = "#2563eb", "#16a34a"
LINES = ["#2563eb", "#0891b2", "#7c3aed", "#db2777", "#ea580c", "#65a30d"]
CARD = {"background": "white", "borderRadius": "10px", "padding": "16px", "boxShadow": "0 1px 3px rgba(0,0,0,.12)"}
CELL = {"padding": "8px 12px", "textAlign": "left", "borderBottom": "1px solid #e5e7eb"}


def battery_figure(sim):
    figure = go.Figure()
    for name, working, color in (("Working", True, WORKING), ("Charging", False, CHARGING)):
        robots = [r for r in sim.robots if r.working is working]
        figure.add_bar(x=[f"Robotino {r.robot_id}" for r in robots], y=[r.battery for r in robots],
                       text=[f"{r.battery} %" for r in robots], textposition="outside",
                       marker_color=color, name=name)
    figure.add_hline(y=config.LOW_BATTERY_PERCENT, line_dash="dash", line_color="#dc2626")
    figure.update_xaxes(categoryorder="array", categoryarray=[f"Robotino {r.robot_id}" for r in sim.robots])
    return style(figure, f"Battery level (robots charge at {config.LOW_BATTERY_PERCENT} %)")


def history_figure(sim, cycles=40):
    start = max(0, len(sim.history) - cycles)
    figure = go.Figure()
    for robot, color in zip(sim.robots, LINES):
        figure.add_scatter(x=list(range(start, len(sim.history))),
                           y=[levels[robot.robot_id] for levels in sim.history[start:]],
                           mode="lines", line_color=color, name=str(robot.robot_id))
    figure.update_xaxes(title="Cycle")
    return style(figure, "Battery history")


def style(figure, title):
    figure.update_layout(title=title, template="plotly_white", height=360, margin=dict(l=45, r=15, t=60, b=45),
                         legend=dict(orientation="h", y=1.12, x=1, xanchor="right"), uirevision="keep")
    figure.update_yaxes(range=[0, 112], ticksuffix=" %", tickvals=[0, 20, 40, 60, 80, 100])
    return figure


def status_table(sim):
    header = html.Tr([html.Th(name, style=CELL) for name in ("Robot", "Model", "Status", "Charger", "Task", "Battery")])
    rows = [
        html.Tr([html.Td(value, style=CELL) for value in (
            f"Robotino {r.robot_id}", r.model, "Working" if r.working else "Charging",
            r.charger_id or "–", r.task or "–", f"{r.battery} %")])
        for r in sim.robots
    ]
    return html.Table([html.Thead(header), html.Tbody(rows)], style={"width": "100%", "borderCollapse": "collapse"})


def create_app(sim, interval_seconds=1.5):
    app = Dash(__name__, title="Robotino charging")
    app.layout = html.Div(
        style={"fontFamily": "system-ui, sans-serif", "background": "#f3f4f6", "padding": "24px",
               "margin": "-8px", "minHeight": "100vh"},
        children=[
            html.H1("Robotino charging simulation", style={"margin": "0 0 4px", "fontSize": "26px"}),
            html.Div(id="summary", style={"color": "#4b5563", "marginBottom": "16px"}),
            html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "16px"}, children=[
                html.Div(dcc.Graph(id="battery"), style=CARD),
                html.Div(dcc.Graph(id="history"), style=CARD),
                html.Div(id="table", style={**CARD, "gridColumn": "1 / -1"}),
            ]),
            dcc.Interval(id="tick", interval=interval_seconds * 1000),
        ],
    )

    @app.callback(Output("battery", "figure"), Output("history", "figure"), Output("table", "children"),
                  Output("summary", "children"), Input("tick", "n_intervals"))
    def refresh(_):
        sim.step()
        summary = (f"Cycle {sim.cycle} · {sum(r.working for r in sim.robots)} robots working · "
                   f"{sum(not r.working for r in sim.robots)} charging · {sim.swaps} swaps so far")
        return battery_figure(sim), history_figure(sim), status_table(sim), summary

    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--seed", type=int, default=None, help="repeatable run")
    parser.add_argument("--start-cycle", type=int, default=0, help="simulate this many cycles before showing")
    args = parser.parse_args()
    sim = FleetSimulation(args.seed)
    for _ in range(args.start_cycle):
        sim.step()
    print(f"Dashboard: http://127.0.0.1:{args.port}/")
    create_app(sim).run(port=args.port)


if __name__ == "__main__":
    main()
