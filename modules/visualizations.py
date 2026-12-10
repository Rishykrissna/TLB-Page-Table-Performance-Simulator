"""Plotly figures for the interactive simulator visualizations."""

from __future__ import annotations

from typing import Any

import plotly.graph_objects as go

from .frame_table import FrameTable
from .page_table import PageTable
from .performance import PerformanceMetrics
from .tlb import TLB


NAVY = "#0b1220"
SURFACE = "#14233d"
TEXT = "#e8eef9"
MUTED = "#9fb1cc"
CYAN = "#8be9fd"
BLUE = "#55b8ff"
PURPLE = "#b48cff"
GREEN = "#54d6c7"
RED = "#ff7b8b"


def _layout(**kwargs: Any) -> dict[str, Any]:
    layout = {
        "paper_bgcolor": NAVY,
        "plot_bgcolor": NAVY,
        "font": {"color": TEXT},
        "margin": {"l": 20, "r": 20, "t": 55, "b": 25},
        "hoverlabel": {"bgcolor": SURFACE, "font": {"color": TEXT}},
    }
    layout.update(kwargs)
    return layout


def tlb_outcomes(metrics: PerformanceMetrics) -> go.Figure:
    fig = go.Figure(go.Pie(
        labels=["TLB Hits", "TLB Misses"],
        values=[metrics.hits, metrics.misses],
        hole=0.62,
        marker={"colors": [GREEN, PURPLE]},
        textinfo="label+percent+value",
        hovertemplate="%{label}: %{value} accesses (%{percent})<extra></extra>",
    ))
    fig.update_layout(**_layout(title="TLB hit / miss distribution", showlegend=True, legend={"orientation": "h", "y": -0.08}))
    return fig


def performance_comparison(metrics: PerformanceMetrics) -> go.Figure:
    labels = ["Without TLB", "Average with TLB"]
    values = [metrics.without_tlb_ns, metrics.with_tlb_ns]
    fig = go.Figure(go.Bar(
        x=labels, y=values, marker_color=[PURPLE, BLUE],
        text=[f"{value:.2f} ns" for value in values], textposition="outside",
        hovertemplate="%{x}: %{y:.2f} ns/access<extra></extra>",
    ))
    fig.update_layout(**_layout(title="Analytical translation time", yaxis_title="Nanoseconds per access", yaxis={"rangemode": "tozero"}))
    fig.add_annotation(x=0.5, y=max(values) * 0.78 if max(values) else 1, text=f"Saved: {metrics.time_saved_ns:.2f} ns/access · Improvement: {metrics.improvement_percent:.1f}%", showarrow=False, font={"color": CYAN, "size": 13})
    return fig


def address_translation_flow(selected: dict[str, Any]) -> go.Figure:
    status = selected["status"]
    hit = selected["tlb_result"] == "Hit"
    active = {"va", "decompose", "lookup", "hitmiss"}
    active.add("frame" if status == "Translated" else "fault")
    if hit:
        active.add("physical")
    elif status == "Translated":
        active.update({"page", "physical"})
    else:
        active.add("page")
    nodes = [
        ("va", "Virtual Address", f"VA {selected['virtual_address']}"),
        ("decompose", "VPN + Offset", f"VPN {selected['vpn']} · offset {selected['offset']}"),
        ("lookup", "TLB Lookup", selected["tlb_result"]),
        ("hitmiss", "TLB Hit / Miss", selected["tlb_result"]),
        ("page", "Page Table Lookup", "Accessed" if selected["page_table_accessed"] else "Skipped on hit"),
        ("frame", "Physical Frame", str(selected["frame"]) if selected["frame"] is not None else "—"),
        ("physical", "Physical Address", str(selected["physical_address"]) if selected["physical_address"] is not None else "—"),
        ("fault", "Page Fault", "Invalid page-table entry"),
    ]
    positions = {"va": (0.05, 0.78), "decompose": (0.22, 0.78), "lookup": (0.39, 0.78), "hitmiss": (0.56, 0.78), "page": (0.56, 0.36), "frame": (0.73, 0.78), "physical": (0.91, 0.78), "fault": (0.73, 0.36)}
    edges = [("va", "decompose"), ("decompose", "lookup"), ("lookup", "hitmiss"), ("hitmiss", "frame" if hit else "page"), ("page", "frame" if status == "Translated" else "fault"), ("frame", "physical")]
    fig = go.Figure()
    for source, target in edges:
        x0, y0 = positions[source]; x1, y1 = positions[target]
        fig.add_trace(go.Scatter(x=[x0, x1], y=[y0, y1], mode="lines", line={"color": MUTED, "width": 2}, hoverinfo="skip", showlegend=False))
    for key, label, detail in nodes:
        x, y = positions[key]
        color = CYAN if key in active else "#263c60"
        fig.add_trace(go.Scatter(x=[x], y=[y], mode="markers+text", marker={"size": 34, "color": color, "line": {"color": TEXT, "width": 1}}, text=[label], textposition="bottom center", customdata=[[detail]], hovertemplate=f"{label}<br>%{{customdata[0]}}<extra></extra>", showlegend=False))
    fig.update_layout(**_layout(title="Selected access translation flow", height=420, xaxis={"visible": False, "range": [-0.04, 1.04]}, yaxis={"visible": False, "range": [0.15, 0.98]}))
    return fig


def memory_mapping(page_table: PageTable, frame_table: FrameTable) -> go.Figure:
    entries = page_table.entries()
    frame_df = frame_table.to_dataframe()
    fig = go.Figure()
    frame_positions = {int(row["Physical Frame"]): i for i, row in frame_df.iterrows()}
    max_rows = max(len(entries), len(frame_positions), 1)
    for entry in entries:
        y = max_rows - entry.virtual_page - 1
        if entry.valid and entry.physical_frame is not None:
            frame_y = max_rows - frame_positions[entry.physical_frame] - 1
            fig.add_trace(go.Scatter(x=[0.22, 0.78], y=[y, frame_y], mode="lines", line={"color": GREEN, "width": 2}, hoverinfo="skip", showlegend=False))
    virtual_x, virtual_y, virtual_colors, virtual_text = [], [], [], []
    for entry in entries:
        virtual_x.append(0.22); virtual_y.append(max_rows - entry.virtual_page - 1)
        virtual_colors.append(GREEN if entry.valid else RED)
        virtual_text.append(f"VPN {entry.virtual_page}: {'mapped' if entry.valid else 'invalid'}")
    fig.add_trace(go.Scatter(x=virtual_x, y=virtual_y, mode="markers+text", text=[f"VPN {e.virtual_page}" for e in entries], textposition="middle left", marker={"size": 24, "color": virtual_colors}, customdata=virtual_text, hovertemplate="%{customdata}<extra></extra>", name="Virtual pages"))
    frame_colors = [GREEN if row["Status"] == "Occupied" else BLUE for _, row in frame_df.iterrows()]
    frame_text = [f"Frame {row['Physical Frame']}: {row['Status']}" for _, row in frame_df.iterrows()]
    fig.add_trace(go.Scatter(x=[0.78] * len(frame_df), y=[max_rows - frame_positions[int(row["Physical Frame"])] - 1 for _, row in frame_df.iterrows()], mode="markers+text", text=[f"Frame {row['Physical Frame']}" for _, row in frame_df.iterrows()], textposition="middle right", marker={"size": 24, "color": frame_colors}, customdata=frame_text, hovertemplate="%{customdata}<extra></extra>", name="Physical frames"))
    fig.update_layout(**_layout(title="Virtual-page to physical-frame mapping", height=max(420, max_rows * 34), xaxis={"visible": False, "range": [0, 1]}, yaxis={"visible": False, "range": [-1, max_rows]}))
    return fig


def tlb_blocks(tlb: TLB, selected: dict[str, Any]) -> go.Figure:
    entries = tlb.entries()
    capacity = tlb.capacity
    fig = go.Figure()
    evicted = selected.get("tlb_evicted_vpn")
    inserted = selected.get("tlb_inserted_vpn")
    for slot in range(capacity):
        if slot < len(entries):
            entry = entries[slot]
            color = CYAN if entry.vpn == inserted else BLUE
            label = f"VPN {entry.vpn} → F{entry.frame}"
            detail = "Newly inserted for selected access" if entry.vpn == inserted else "Current TLB entry"
        else:
            color = "#263c60"; label = "Empty"; detail = "Free TLB slot"
        fig.add_trace(go.Bar(x=[slot], y=[1], marker_color=color, text=[label], textposition="inside", customdata=[detail], hovertemplate="%{text}<br>%{customdata}<extra></extra>", showlegend=False))
    if evicted is not None:
        fig.add_trace(go.Bar(x=[capacity + 0.8], y=[1], marker_color=RED, text=[f"Evicted VPN {evicted}"], textposition="inside", hovertemplate="Evicted by selected access<extra></extra>", showlegend=False))
    fig.update_layout(**_layout(title=f"TLB blocks · {tlb.policy} replacement · {tlb.replacements} total replacements", height=300, barmode="overlay", xaxis={"tickmode": "array", "tickvals": list(range(capacity)) + ([capacity + 0.8] if evicted is not None else []), "ticktext": [f"Slot {i + 1}" for i in range(capacity)] + (["Evicted"] if evicted is not None else [])}, yaxis={"visible": False, "range": [0, 1.15]}))
    return fig
