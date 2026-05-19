from pathlib import Path

import plotly.graph_objects as go

from schema import ChartSpec


def chart_spec_to_figure(spec: ChartSpec) -> go.Figure:
    if spec.chart_type == "bar":
        trace = go.Bar(x=spec.x, y=spec.y)
    elif spec.chart_type == "line":
        trace = go.Scatter(x=spec.x, y=spec.y, mode="lines+markers")
    elif spec.chart_type in ("pie", "donut"):
        trace = go.Pie(labels=spec.x, values=spec.y, hole=0.4 if spec.chart_type == "donut" else 0)
    else:
        raise ValueError(f"Unsupported chart_type: {spec.chart_type}")

    fig = go.Figure(data=[trace])
    fig.update_layout(title=spec.title)
    if spec.y_label and spec.chart_type in ("bar", "line"):
        fig.update_yaxes(title_text=spec.y_label)
    return fig


def render_chart_png(spec: ChartSpec, path: Path, width: int = 1200, height: int = 700, scale: int = 2) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig = chart_spec_to_figure(spec)
    fig.write_image(str(path), width=width, height=height, scale=scale)
