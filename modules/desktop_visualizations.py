"""PyQtGraph and Matplotlib-backed views for the desktop application."""

from __future__ import annotations

import math
from typing import Any

import matplotlib.pyplot as plt
import pyqtgraph as pg
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.patches import Patch
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QBrush, QPolygonF
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from .frame_table import FrameTable
from .page_table import PageTable
from .performance import PerformanceMetrics
from .tlb import TLB


BACKGROUND = "#101820"
CARD = "#20364D"
NAVY = "#172638"
TEAL = "#00D9FF"
CYAN = TEAL
BLUE = "#4D8FE8"
PURPLE = "#A78BFA"
ORANGE = "#F5B041"
TEXT = "#EAF2F8"
MUTED = "#AFC0D0"
BORDER = "#334B63"
GREEN = "#2ECC71"
RED = "#FF647C"


def _plot_widget(title: str) -> pg.PlotWidget:
    plot = pg.PlotWidget()
    plot.setBackground(CARD)
    plot.hideAxis("bottom")
    plot.hideAxis("left")
    plot.setMenuEnabled(False)
    plot.setMouseEnabled(x=False, y=False)
    plot.showGrid(x=False, y=False)
    plot.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Ignored)
    plot.setMinimumHeight(0)
    return plot


def _label(plot: pg.PlotWidget, text: str, x: float, y: float, color: str = TEXT, font_size: int = 9, text_width: int = 92) -> None:
    item = pg.TextItem(text=text, color=color, anchor=(0.5, 0.5))
    item.setFont(QFont("Arial", font_size))
    item.setTextWidth(text_width)
    item.setPos(x, y)
    plot.addItem(item)


def _flow_node(title: str, detail: str, active: bool = True) -> QFrame:
    node = QFrame()
    node.setObjectName("flowNode")
    node.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
    node.setMinimumWidth(74)
    node.setStyleSheet(
        f"QFrame#flowNode {{ background: {'#124A62' if active else '#26394A'}; "
        f"border: 1px solid {'#00D9FF' if active else '#536A7C'}; border-radius: 8px; }}"
    )
    layout = QVBoxLayout(node)
    layout.setContentsMargins(6, 5, 6, 5)
    layout.setSpacing(2)
    title_label = QLabel(title)
    title_label.setAlignment(Qt.AlignCenter)
    title_label.setWordWrap(True)
    title_label.setStyleSheet(f"color: {TEXT if active else MUTED}; font-size: 10px; font-weight: 600; background: transparent; border: 0;")
    detail_label = QLabel(detail)
    detail_label.setAlignment(Qt.AlignCenter)
    detail_label.setWordWrap(True)
    detail_label.setStyleSheet(f"color: {TEAL if active else MUTED}; font-size: 9px; background: transparent; border: 0;")
    layout.addWidget(title_label)
    layout.addWidget(detail_label)
    return node


def _flow_arrow(text: str = "→") -> QLabel:
    arrow = QLabel(text)
    arrow.setAlignment(Qt.AlignCenter)
    arrow.setMinimumWidth(20)
    arrow.setStyleSheet(f"color: {TEAL}; font-size: 18px; font-weight: 600; background: transparent;")
    return arrow


class FlowWidget(QWidget):
    """Persistent, layout-managed translation flow diagram."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("flowDiagram")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Ignored)
        self.setStyleSheet(f"QWidget#flowDiagram {{ background: {CARD}; }}")
        layout = QGridLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setHorizontalSpacing(4)
        layout.setVerticalSpacing(4)
        for column in range(7):
            layout.setColumnStretch(column, 1 if column % 2 == 0 else 0)
        layout.setRowStretch(0, 1)
        layout.setRowStretch(1, 1)
        self.nodes: dict[str, tuple[QFrame, QLabel, QLabel]] = {}

        top = [("va", "Virtual address"), ("vpn", "VPN + offset"), ("lookup", "TLB lookup"), ("result", "TLB hit / miss")]
        for index, (key, title) in enumerate(top):
            column = index * 2
            layout.addWidget(self._create_node(key, title), 0, column)
            if index < len(top) - 1:
                layout.addWidget(_flow_arrow(), 0, column + 1)
        layout.addWidget(_flow_arrow("v"), 1, 6)
        layout.addWidget(self._create_node("fault", "Page fault"), 1, 0)
        layout.addWidget(self._create_node("physical", "Physical address"), 1, 2)
        layout.addWidget(_flow_arrow("<"), 1, 3)
        layout.addWidget(self._create_node("frame", "Physical frame"), 1, 4)
        layout.addWidget(_flow_arrow("<"), 1, 5)
        layout.addWidget(self._create_node("page_table", "Page table"), 1, 6)

    def _create_node(self, key: str, title: str) -> QFrame:
        node = _flow_node(title, "—", False)
        labels = node.findChildren(QLabel)
        self.nodes[key] = (node, labels[0], labels[1])
        return node

    @staticmethod
    def _display_value(value: Any) -> str:
        if value is None or (isinstance(value, float) and math.isnan(value)):
            return "—"
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        return str(value)

    @staticmethod
    def _set_active(node: QFrame, title: QLabel, detail: QLabel, active: bool) -> None:
        node.setStyleSheet(
            f"QFrame#flowNode {{ background: {'#124A62' if active else '#26394A'}; "
            f"border: 1px solid {'#00D9FF' if active else '#536A7C'}; border-radius: 8px; }}"
        )
        title.setStyleSheet(f"color: {TEXT if active else MUTED}; font-size: 10px; font-weight: 600; background: transparent; border: 0;")
        detail.setStyleSheet(f"color: {TEAL if active else MUTED}; font-size: 9px; background: transparent; border: 0;")

    def update(self, selected: dict[str, Any] | None) -> None:
        if not selected:
            selected = {"status": "", "tlb_result": "—", "virtual_address": "—", "vpn": "—", "offset": "—", "frame": None, "physical_address": None, "page_table_accessed": False}
        status = selected["status"]
        hit = selected["tlb_result"] == "Hit"
        values = {
            "va": (f"VA {selected['virtual_address']}", True),
            "vpn": (f"VPN {selected['vpn']} · off {selected['offset']}", True),
            "lookup": (selected["tlb_result"], True),
            "result": ("Hit" if hit else "Miss", True),
            "frame": (self._display_value(selected["frame"]), status == "Translated"),
            "page_table": ("Accessed" if selected["page_table_accessed"] else "Skipped", not hit),
            "physical": (self._display_value(selected["physical_address"]), status == "Translated"),
            "fault": ("Invalid page", status == "Page Fault"),
        }
        for key, (detail, active) in values.items():
            node, title, detail_label = self.nodes[key]
            detail_label.setText(detail)
            self._set_active(node, title, detail_label, active)


def make_flow_plot(selected: dict[str, Any] | None = None) -> FlowWidget:
    widget = FlowWidget()
    widget.update(selected)
    return widget


class MemoryMappingWidget(QWidget):
    """Responsive two-sided virtual-page to physical-frame memory map."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumHeight(0)
        self._entries: list[Any] = []
        self._frames: list[dict[str, Any]] = []
        self._selected_vpn: int | None = None
        self._changed_vpn: int | None = None
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Ignored)

    def set_mapping(self, page_table: PageTable | None, frame_table: FrameTable | None, selected_vpn: Any = None, changed_vpn: Any = None) -> None:
        self._entries = page_table.entries() if page_table is not None else []
        self._frames = frame_table.to_dataframe().to_dict("records") if frame_table is not None else []
        self._selected_vpn = self._as_int(selected_vpn)
        self._changed_vpn = self._as_int(changed_vpn)
        visual_rows = max(len(self._entries), len(self._frames), 1)
        self.setMinimumHeight(max(300, 56 + visual_rows * 14))
        self.updateGeometry()
        self.update()

    @staticmethod
    def _as_int(value: Any) -> int | None:
        if value is None:
            return None
        try:
            if isinstance(value, float) and math.isnan(value):
                return None
            return int(value)
        except (TypeError, ValueError):
            return None

    def _layout(self) -> tuple[QRectF, QRectF, dict[int, float], dict[int, float]]:
        width = max(float(self.width()), 240.0)
        height = max(float(self.height()), 120.0)
        block_width = min(112.0, max(70.0, width * 0.18))
        left_x = 12.0
        right_x = width - block_width - 12.0
        top = 26.0
        bottom = max(top + 24.0, height - 34.0)
        row_height = max(10.0, min(25.0, (bottom - top) / max(len(self._entries), len(self._frames), 1) * 0.72))
        page_step = (bottom - top) / max(len(self._entries), 1)
        frame_step = (bottom - top) / max(len(self._frames), 1)
        page_y = {entry.virtual_page: top + i * page_step + (page_step - row_height) / 2 for i, entry in enumerate(self._entries)}
        frame_y = {int(row["Physical Frame"]): top + i * frame_step + (frame_step - row_height) / 2 for i, row in enumerate(self._frames)}
        return QRectF(left_x, 0, block_width, height), QRectF(right_x, 0, block_width, height), page_y, frame_y

    def _draw_arrow(self, painter: QPainter, start: QPointF, end: QPointF, color: QColor, route: float) -> None:
        mid_x = (start.x() + end.x()) / 2 + route
        path = QPainterPath(start)
        path.cubicTo(QPointF(mid_x, start.y()), QPointF(mid_x, end.y()), end)
        painter.setPen(QPen(color, 1.6))
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(path)
        direction = end - QPointF(mid_x, end.y())
        length = max(math.hypot(direction.x(), direction.y()), 1.0)
        ux, uy = direction.x() / length, direction.y() / length
        size = 5.0
        left = QPointF(end.x() - ux * size - uy * size * 0.55, end.y() - uy * size + ux * size * 0.55)
        right = QPointF(end.x() - ux * size + uy * size * 0.55, end.y() - uy * size - ux * size * 0.55)
        painter.setBrush(QBrush(color))
        painter.drawPolygon(QPolygonF([end, left, right]))

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor(CARD))
        left_rect, right_rect, page_y, frame_y = self._layout()
        painter.setPen(QColor(TEAL))
        painter.setFont(QFont("Arial", 8, QFont.Bold))
        painter.drawText(QRectF(left_rect.left(), 4, left_rect.width(), 16), Qt.AlignCenter, "VIRTUAL")
        painter.drawText(QRectF(right_rect.left(), 4, right_rect.width(), 16), Qt.AlignCenter, "PHYSICAL")
        block_height = next(iter(page_y.values()), 30.0)
        if len(page_y) > 1:
            block_height = min(25.0, max(10.0, abs(list(page_y.values())[1] - list(page_y.values())[0]) * 0.72))
        block_height = max(10.0, min(25.0, block_height))
        frame_lookup = {self._as_int(row.get("Physical Frame")): row for row in self._frames}
        for entry in self._entries:
            if not entry.valid or entry.physical_frame is None or entry.physical_frame not in frame_y:
                continue
            start = QPointF(left_rect.right(), page_y[entry.virtual_page] + block_height / 2)
            end = QPointF(right_rect.left(), frame_y[entry.physical_frame] + block_height / 2)
            selected = entry.virtual_page == self._selected_vpn
            changed = entry.virtual_page == self._changed_vpn
            self._draw_arrow(painter, start, end, QColor(CYAN if selected else ORANGE if changed else GREEN), (entry.virtual_page % 5 - 2) * 5.0)
        for entry in self._entries:
            y = page_y[entry.virtual_page]
            selected = entry.virtual_page == self._selected_vpn
            changed = entry.virtual_page == self._changed_vpn
            color = QColor(CYAN if selected else ORANGE if changed else GREEN if entry.valid else RED)
            painter.setBrush(QBrush(color))
            painter.setPen(QPen(QColor(TEXT), 0.8))
            painter.drawRoundedRect(QRectF(left_rect.left(), y, left_rect.width(), block_height), 4, 4)
            painter.setPen(QColor(BACKGROUND if color != QColor(RED) else TEXT))
            painter.setFont(QFont("Arial", 7 if block_height < 15 else 8, QFont.Bold))
            painter.drawText(QRectF(left_rect.left() + 2, y, left_rect.width() - 4, block_height), Qt.AlignCenter, f"VP{entry.virtual_page}")
        for frame, y in frame_y.items():
            row = frame_lookup.get(frame, {})
            occupied = row.get("Status") == "Occupied"
            mapped_entry = next((entry for entry in self._entries if entry.valid and entry.physical_frame == frame), None)
            selected = mapped_entry is not None and mapped_entry.virtual_page == self._selected_vpn
            changed = mapped_entry is not None and mapped_entry.virtual_page == self._changed_vpn
            color = QColor(CYAN if selected else ORANGE if changed else GREEN if occupied else "#6B7785")
            painter.setBrush(QBrush(color))
            painter.setPen(QPen(QColor(TEXT), 0.8))
            painter.drawRoundedRect(QRectF(right_rect.left(), y, right_rect.width(), block_height), 4, 4)
            label = f"PF{frame}  {'USED' if occupied else 'FREE'}"
            painter.setPen(QColor(BACKGROUND if occupied or selected or changed else TEXT))
            painter.setFont(QFont("Arial", 7 if block_height < 15 else 8, QFont.Bold))
            painter.drawText(QRectF(right_rect.left() + 2, y, right_rect.width() - 4, block_height), Qt.AlignCenter, label)
        self._draw_legend(painter, self.height() - 18)

    def _draw_legend(self, painter: QPainter, y: float) -> None:
        items = [(GREEN, "mapped"), (RED, "not present"), ("#6B7785", "free"), (CYAN, "selected"), (ORANGE, "changed")]
        x = 8.0
        painter.setFont(QFont("Arial", 7))
        for color, label in items:
            painter.setBrush(QBrush(QColor(color)))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(QRectF(x, y + 2, 8, 8), 2, 2)
            painter.setPen(QColor(MUTED))
            painter.drawText(QRectF(x + 11, y, 62, 12), Qt.AlignLeft | Qt.AlignVCenter, label)
            x += 72

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.update()


def make_mapping_plot(page_table: PageTable | None = None, frame_table: FrameTable | None = None) -> MemoryMappingWidget:
    widget = MemoryMappingWidget()
    widget.set_mapping(page_table, frame_table)
    return widget


class TLBPlot(pg.PlotWidget):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setBackground(CARD)
        self.hideAxis("bottom")
        self.hideAxis("left")
        self.setMenuEnabled(False)
        self.setMouseEnabled(x=False, y=False)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Ignored)

    def update(self, tlb: TLB | None, selected: dict[str, Any] | None) -> None:
        self.clear()
        if tlb is None:
            self.setXRange(0, 1)
            self.setYRange(0, 1)
            return
        selected = selected or {}
        evicted = selected.get("tlb_evicted_vpn")
        inserted = selected.get("tlb_inserted_vpn")
        entries = tlb.entries()
        for slot in range(tlb.capacity):
            if slot < len(entries):
                entry = entries[slot]
                color = CYAN if entry.vpn == inserted else BLUE
                text = f"V{entry.vpn}\nF{entry.frame}"
            else:
                color = BORDER
                text = "Empty"
            self.addItem(pg.BarGraphItem(x=[slot], height=[1], width=0.75, brush=pg.mkBrush(color), pen=pg.mkPen(TEXT)))
            _label(self, text, slot, 0.5, TEXT, font_size=8, text_width=34)
            _label(self, f"S{slot + 1}", slot, -0.2, MUTED, font_size=8, text_width=28)
        if evicted is not None and not (isinstance(evicted, float) and math.isnan(evicted)):
            slot = tlb.capacity + 1
            self.addItem(pg.BarGraphItem(x=[slot], height=[1], width=0.75, brush=pg.mkBrush(RED), pen=pg.mkPen(TEXT)))
            _label(self, "EVICT", slot, 0.5, TEXT, font_size=7, text_width=36)
            _label(self, f"VPN {evicted}", slot, -0.2, RED, font_size=7, text_width=46)
        self.setXRange(-1, tlb.capacity + 2)
        self.setYRange(-0.4, 1.2)


def make_tlb_plot(tlb: TLB | None = None, selected: dict[str, Any] | None = None) -> TLBPlot:
    plot = TLBPlot()
    plot.update(tlb, selected)
    return plot


class ChartCanvas(QWidget):
    """Matplotlib canvas wrapper for Qt layouts."""

    def __init__(self, figure: plt.Figure, parent: QWidget | None = None):
        super().__init__(parent)
        self.canvas = FigureCanvasQTAgg(figure)
        self.canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Ignored)
        self.canvas.setMinimumHeight(0)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Ignored)
        layout = QVBoxLayout(self); layout.setContentsMargins(0, 0, 0, 0); layout.addWidget(self.canvas)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.canvas.draw_idle()


class OutcomeChart(ChartCanvas):
    def __init__(self, parent: QWidget | None = None):
        fig, ax = plt.subplots(figsize=(5, 3), facecolor=CARD, constrained_layout=True)
        self.ax = ax
        super().__init__(fig, parent)

    def update(self, metrics: PerformanceMetrics | None) -> None:
        self.ax.clear()
        self.ax.set_facecolor(CARD)
        if metrics is None:
            self.canvas.draw_idle()
            return
        total = metrics.hits + metrics.misses
        values = [metrics.hits, metrics.misses] if total else [1]
        pie_args = {
            "labels": None,
            "colors": [TEAL, PURPLE] if total else [BORDER],
            "wedgeprops": {"width": 0.42, "edgecolor": CARD, "linewidth": 1},
            "textprops": {"color": TEXT, "fontsize": 8},
        }
        wedges, _ = self.ax.pie(values, **pie_args)
        if not total:
            self.ax.text(0, 0, "No accesses", ha="center", va="center", color=TEXT, fontsize=8)
        else:
            self.ax.text(0, 0, f"{metrics.hit_ratio:.0%}\nHIT RATE", ha="center", va="center", color=TEXT, fontsize=8, fontweight="bold")
        handles = wedges if total else [Patch(facecolor=TEAL), Patch(facecolor=PURPLE)]
        hit_pct = metrics.hits / total * 100 if total else 0.0
        miss_pct = metrics.misses / total * 100 if total else 0.0
        self.ax.legend(handles, [f"Hits {metrics.hits} · {hit_pct:.0f}%", f"Misses {metrics.misses} · {miss_pct:.0f}%"], loc="lower center", bbox_to_anchor=(0.5, -0.04), ncol=2, frameon=False, labelcolor=TEXT, fontsize=8)
        self.ax.set_aspect("equal")
        self.canvas.draw_idle()


class PerformanceChart(ChartCanvas):
    def __init__(self, parent: QWidget | None = None):
        fig, ax = plt.subplots(figsize=(5, 3), facecolor=CARD, constrained_layout=True)
        self.ax = ax
        super().__init__(fig, parent)

    def update(self, metrics: PerformanceMetrics | None) -> None:
        self.ax.clear()
        self.ax.set_facecolor(CARD)
        if metrics is None:
            self.canvas.draw_idle()
            return
        bars = self.ax.bar(["Without TLB", "With TLB"], [metrics.without_tlb_ns, metrics.with_tlb_ns], color=[ORANGE, BLUE], width=0.55)
        self.ax.set_ylabel("ns / access", color=TEXT, fontsize=8, labelpad=4)
        self.ax.tick_params(colors=TEXT, labelsize=8, pad=3)
        self.ax.set_ylim(0, max(metrics.without_tlb_ns, metrics.with_tlb_ns, 1) * 1.25)
        [spine.set_color(MUTED) for spine in self.ax.spines.values()]
        for bar in bars:
            self.ax.annotate(f"{bar.get_height():.1f} ns", xy=(bar.get_x() + bar.get_width() / 2, bar.get_height()), xytext=(0, 4), textcoords="offset points", ha="center", va="bottom", color=TEXT, fontsize=8)
        self.canvas.draw_idle()


def make_outcome_chart(metrics: PerformanceMetrics | None = None) -> OutcomeChart:
    chart = OutcomeChart()
    chart.update(metrics)
    return chart


def make_performance_chart(metrics: PerformanceMetrics | None = None) -> PerformanceChart:
    chart = PerformanceChart()
    chart.update(metrics)
    return chart
