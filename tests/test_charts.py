from pathlib import Path

import plotly.graph_objects as go

from charts import chart_spec_to_figure, render_chart_png
from schema import ChartSpec


def test_chart_spec_to_figure_bar():
    spec = ChartSpec(
        title="Adoption by stack",
        chart_type="bar",
        x=["Python", "TS", "Go"],
        y=[62.0, 58.0, 31.0],
        y_label="% of teams",
        source_index=0,
    )
    fig = chart_spec_to_figure(spec)
    assert isinstance(fig, go.Figure)
    assert len(fig.data) == 1
    assert isinstance(fig.data[0], go.Bar)
    assert fig.layout.title.text == "Adoption by stack"


def test_render_chart_png_writes_file(tmp_path: Path):
    spec = ChartSpec(
        title="Test chart",
        chart_type="bar",
        x=["A", "B", "C"],
        y=[1.0, 2.0, 3.0],
        y_label=None,
        source_index=0,
    )
    out = tmp_path / "chart.png"
    render_chart_png(spec, out)
    assert out.exists()
    assert out.stat().st_size > 0
