"""Native PySide6 desktop application for the TLB simulator."""

from __future__ import annotations

import sys

import pandas as pd
from PySide6.QtCore import QEvent, QTimer, Qt
from pathlib import Path

from PySide6.QtGui import QColor, QFontDatabase
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from modules.address_generator import generate_addresses, parse_manual_addresses, validate_address_space
from modules.desktop_visualizations import make_flow_plot, make_mapping_plot, make_outcome_chart, make_performance_chart, make_tlb_plot
from modules.simulation import SimulationResult, run_simulation


BACKGROUND = "#101820"
SIDEBAR = "#172638"
CARD = "#20364D"
NAVY = "#172638"
TEAL = "#00D9FF"
BLUE = "#4D8FE8"
PURPLE = "#A78BFA"
ORANGE = "#F5B041"
TEXT = "#EAF2F8"
SECONDARY = "#AFC0D0"
BORDER = "#334B63"
GREEN = "#2ECC71"
RED = "#FF647C"


class ResponsiveContentWidget(QWidget):
    """Widget whose layout can react to the QScrollArea viewport width."""

    def __init__(self, resize_callback, parent: QWidget | None = None):
        super().__init__(parent)
        self._resize_callback = resize_callback

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._resize_callback(self.width())


class SimulatorWindow(QMainWindow):
    """Responsive desktop shell around the existing simulation engine."""

    def __init__(self) -> None:
        super().__init__()
        self._load_fallback_font()
        self.addresses: list[int] = []
        self.result: SimulationResult | None = None
        self.history: list[SimulationResult] = []
        self.metric_values: list[QLabel] = []
        self.metric_cards: list[QFrame] = []
        self.setWindowTitle("TLB and Page Table Performance Simulator")
        self.setMinimumSize(960, 650)
        self.resize(1380, 860)
        self._apply_theme()
        self._build_ui()
        self._relayout_overview()

    @staticmethod
    def _load_fallback_font() -> None:
        """Keep Qt text readable in minimal/offscreen Windows runtimes."""
        for font_path in (Path("C:/Windows/Fonts/arial.ttf"), Path("C:/Windows/Fonts/segoeui.ttf")):
            if font_path.exists():
                QFontDatabase.addApplicationFont(str(font_path))
                return

    def _apply_theme(self) -> None:
        spin_up_arrow = (Path(__file__).resolve().parent / "assets" / "spin-up.svg").as_posix()
        spin_down_arrow = (Path(__file__).resolve().parent / "assets" / "spin-down.svg").as_posix()
        self.setStyleSheet(f"""
            QMainWindow, QWidget {{ background: {BACKGROUND}; color: {TEXT}; font-family: Arial; font-size: 13px; }}
            QScrollArea {{ border: 0; background: transparent; }}
            QScrollBar:vertical {{ width: 12px; background: {SIDEBAR}; margin: 2px; border-radius: 6px; }}
            QScrollBar::handle:vertical {{ background: #55718D; min-height: 28px; border-radius: 5px; }}
            QScrollBar::handle:vertical:hover {{ background: {TEAL}; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
            QWidget#sidebarPanel {{ background: {SIDEBAR}; }}
            QGroupBox {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 10px; margin-top: 12px; padding: 14px; }}
            QGroupBox::title {{ subcontrol-origin: margin; left: 12px; padding: 0 6px; color: {TEAL}; font-weight: 600; background: {CARD}; }}
            QTabWidget::pane {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 10px; top: -1px; }}
            QTabBar::tab {{ background: transparent; color: {SECONDARY}; padding: 9px 11px; border-bottom: 2px solid transparent; }}
            QTabBar::tab:selected {{ color: {TEXT}; border-bottom: 2px solid {TEAL}; font-weight: 600; }}
            QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QTextEdit {{ background: {SIDEBAR}; color: {TEXT}; border: 1px solid {BORDER}; border-radius: 6px; padding: 6px 8px; selection-background-color: {TEAL}; }}
            QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{ border: 1px solid {TEAL}; }}
            QSpinBox, QDoubleSpinBox {{ padding: 4px 22px 4px 8px; min-height: 36px; }}
            QSpinBox::up-button, QDoubleSpinBox::up-button {{ subcontrol-origin: border; subcontrol-position: top right; width: 18px; height: 14px; background: #263D55; border-left: 1px solid {BORDER}; border-top-right-radius: 5px; }}
            QSpinBox::down-button, QDoubleSpinBox::down-button {{ subcontrol-origin: border; subcontrol-position: bottom right; width: 18px; height: 14px; background: #263D55; border-left: 1px solid {BORDER}; border-bottom-right-radius: 5px; }}
            QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{ image: url({spin_up_arrow}); width: 10px; height: 8px; }}
            QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{ image: url({spin_down_arrow}); width: 10px; height: 8px; }}
            QPushButton {{ background: #263D55; color: {TEXT}; border: 1px solid {BORDER}; border-radius: 6px; padding: 8px 12px; font-weight: 600; }}
            QPushButton:hover {{ background: #2D506D; border-color: {TEAL}; }}
            QPushButton#primary {{ background: {TEAL}; color: {BACKGROUND}; border-color: {TEAL}; }}
            QPushButton#primary:hover {{ background: #52E5FF; }}
            QPushButton#warning {{ color: {ORANGE}; }}
            QTableWidget {{ background: {SIDEBAR}; alternate-background-color: #20364A; color: {TEXT}; gridline-color: {BORDER}; border: 1px solid {BORDER}; border-radius: 6px; }}
            QHeaderView::section {{ background: {NAVY}; color: {TEXT}; padding: 7px; border: 0; border-bottom: 1px solid {BORDER}; font-weight: 600; }}
            QListWidget {{ background: {SIDEBAR}; border: 1px solid {BORDER}; border-radius: 6px; padding: 6px; }}
            QSplitter::handle {{ background: {BORDER}; }}
            QStatusBar {{ background: {CARD}; color: {SECONDARY}; border-top: 1px solid {BORDER}; }}
        """)

    def _build_ui(self) -> None:
        root = QWidget(); self.setCentralWidget(root)
        root_layout = QVBoxLayout(root); root_layout.setContentsMargins(20, 18, 20, 16); root_layout.setSpacing(14)

        header = QWidget(); header_layout = QVBoxLayout(header); header_layout.setContentsMargins(0, 0, 0, 0); header_layout.setSpacing(2)
        title = QLabel("TLB and Page Table Performance Simulator"); title.setWordWrap(True); title.setStyleSheet(f"font-size: 24px; font-weight: 700; color: {TEAL};")
        subtitle = QLabel("Explore virtual-memory translation, TLB replacement, page faults, and analytical access time."); subtitle.setWordWrap(True); subtitle.setStyleSheet(f"color: {SECONDARY}; font-size: 14px;")
        header_layout.addWidget(title); header_layout.addWidget(subtitle); root_layout.addWidget(header)

        body = QSplitter(Qt.Horizontal); body.setChildrenCollapsible(False); body.setHandleWidth(8)
        config_scroll = self._build_configuration_panel(); config_scroll.setMinimumWidth(300); config_scroll.setMaximumWidth(370)
        body.addWidget(config_scroll)

        self.right_scroll = QScrollArea(); self.right_scroll.setObjectName("rightContentScroll"); self.right_scroll.setWidgetResizable(True); self.right_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded); self.right_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content = QWidget(); content_layout = QVBoxLayout(content); content_layout.setContentsMargins(8, 0, 8, 8); content_layout.setSpacing(12)
        self._build_overview(content_layout)
        self.tabs = QTabWidget(); self.tabs.setUsesScrollButtons(True); self.tabs.setMovable(False); self.tabs.setMinimumHeight(700); self.tabs.tabBar().setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred); content_layout.addWidget(self.tabs, 1)
        self._create_tabs()
        self.right_scroll.setWidget(content)
        body.addWidget(self.right_scroll); body.setStretchFactor(0, 0); body.setStretchFactor(1, 1); body.setSizes([330, 1030]); root_layout.addWidget(body, 1)
        self.statusBar().showMessage("Ready. Generate or enter virtual addresses to begin.")

    def _build_configuration_panel(self) -> QScrollArea:
        scroll = QScrollArea(); scroll.setObjectName("configurationScroll"); scroll.setWidgetResizable(True); scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded); scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        panel = QWidget(); panel.setObjectName("sidebarPanel"); panel.setMinimumWidth(300); panel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        layout = QVBoxLayout(panel); layout.setContentsMargins(4, 4, 8, 4); layout.setSpacing(12)
        config = QGroupBox("Simulation Configuration"); config.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred); form = QFormLayout(config); form.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter); form.setHorizontalSpacing(10); form.setVerticalSpacing(8); form.setContentsMargins(10, 10, 10, 8); form.setRowWrapPolicy(QFormLayout.DontWrapRows)
        self.address_space = self._int_spin(256, 16, 1_000_000, 16); self.page_size = self._int_spin(16, 1, 1_000_000); self.num_frames = self._int_spin(8, 1, 100_000); self.tlb_capacity = self._int_spin(4, 1, 100_000); self.policy = QComboBox(); self.policy.setMinimumWidth(140); self.policy.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed); self.policy.addItems(["LRU", "FIFO"]); self.tlb_lookup = self._float_spin(10); self.tlb_lookup.setSuffix(" ns"); self.memory_access = self._float_spin(100); self.memory_access.setSuffix(" ns"); self.num_addresses = self._int_spin(20, 1, 1_000_000); self.seed = self._int_spin(42, 0, 2_147_483_647)
        settings = [("Address space", self.address_space), ("Page size", self.page_size), ("Physical frames", self.num_frames), ("TLB capacity", self.tlb_capacity), ("Replacement", self.policy), ("TLB lookup", self.tlb_lookup), ("Memory access", self.memory_access), ("Address count", self.num_addresses), ("Random seed", self.seed)]
        for label, widget in settings:
            label_widget = QLabel(label); label_widget.setMinimumWidth(112); widget.setMinimumHeight(36); form.addRow(label_widget, widget)
        layout.addWidget(config)

        actions = QGroupBox("Simulation Actions"); actions_layout = QHBoxLayout(actions); actions_layout.setSpacing(6); actions_layout.setContentsMargins(8, 8, 8, 8)
        self.generate_button = QPushButton("Generate"); self.generate_button.setToolTip("Generate virtual addresses"); self.generate_button.clicked.connect(self.generate)
        self.run_button = QPushButton("Run"); self.run_button.setToolTip("Run the simulation"); self.run_button.setObjectName("primary"); self.run_button.clicked.connect(self.run)
        self.reset_button = QPushButton("Reset"); self.reset_button.setToolTip("Reset the current simulation"); self.reset_button.setObjectName("warning"); self.reset_button.clicked.connect(self.reset)
        for button in (self.generate_button, self.run_button, self.reset_button): button.setMinimumHeight(36); button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed); actions_layout.addWidget(button)
        layout.addWidget(actions)

        custom = QGroupBox("Custom Address Sequence"); custom_layout = QHBoxLayout(custom); custom_layout.setSpacing(6); custom_layout.setContentsMargins(8, 8, 8, 8)
        self.manual_addresses = QLineEdit(); self.manual_addresses.setPlaceholderText("Example: 0, 17, 34, 0"); self.manual_addresses.setClearButtonEnabled(True)
        self.use_custom = QPushButton("Use Sequence"); self.use_custom.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed); self.use_custom.clicked.connect(self.use_custom_addresses)
        self.manual_addresses.setMinimumHeight(36); self.use_custom.setMinimumHeight(36)
        custom_layout.addWidget(self.manual_addresses, 1); custom_layout.addWidget(self.use_custom, 1); layout.addWidget(custom)
        self.config_status = QLabel("Settings are applied when you run a simulation."); self.config_status.setWordWrap(True); self.config_status.setStyleSheet(f"color: {SECONDARY}; padding: 4px;"); layout.addWidget(self.config_status); layout.addStretch(); scroll.setWidget(panel); return scroll

    @staticmethod
    def _int_spin(value: int, minimum: int, maximum: int, step: int = 1) -> QSpinBox:
        spin = QSpinBox(); spin.setRange(minimum, maximum); spin.setValue(value); spin.setSingleStep(step); spin.setMinimumWidth(140); spin.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed); return spin

    @staticmethod
    def _float_spin(value: float) -> QDoubleSpinBox:
        spin = QDoubleSpinBox(); spin.setRange(0, 1_000_000); spin.setDecimals(2); spin.setValue(value); spin.setMinimumWidth(140); spin.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed); return spin

    def _build_overview(self, parent_layout: QVBoxLayout) -> None:
        self.overview_grid = QGridLayout(); self.overview_grid.setHorizontalSpacing(10); self.overview_grid.setVerticalSpacing(8); self.metric_values = []; self.metric_cards = []
        for title in ["Total Accesses", "TLB Hits", "TLB Misses", "Hit Ratio", "Effective Access Time With TLB", "Performance Improvement"]: self.metric_cards.append(self._metric_card(title))
        parent_layout.addLayout(self.overview_grid)

    def _relayout_overview(self) -> None:
        if not hasattr(self, "overview_grid"): return
        while self.overview_grid.count(): self.overview_grid.takeAt(0)
        columns = 6 if self.width() >= 1200 else 3
        for index, card in enumerate(self.metric_cards): self.overview_grid.addWidget(card, index // columns, index % columns)
        for column in range(columns): self.overview_grid.setColumnStretch(column, 1)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        QTimer.singleShot(0, self._relayout_overview)

    def _metric_card(self, title: str) -> QFrame:
        card = QFrame(); card.setObjectName("metricCard"); card.setMinimumHeight(68); card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred); card.setStyleSheet(f"QFrame#metricCard {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 10px; }}")
        layout = QVBoxLayout(card); layout.setContentsMargins(14, 10, 14, 10); layout.setSpacing(2); caption = QLabel(title); caption.setWordWrap(True); caption.setStyleSheet(f"color: {SECONDARY}; font-size: 11px;"); value = QLabel("—"); value.setAlignment(Qt.AlignLeft | Qt.AlignVCenter); value.setStyleSheet(f"color: {TEAL}; font-size: 19px; font-weight: 700;"); layout.addWidget(caption); layout.addWidget(value); self.metric_values.append(value); return card

    def _create_tabs(self) -> None:
        self.trace_tab = QWidget(); self.tlb_tab = QWidget(); self.memory_tab = QWidget(); self.performance_tab = QWidget(); self.visual_tab = QWidget(); self.history_tab = QWidget(); self.about_tab = QWidget()
        for widget, label in [(self.trace_tab, "Translation Trace"), (self.tlb_tab, "TLB Monitor"), (self.memory_tab, "Memory Tables"), (self.performance_tab, "Performance"), (self.visual_tab, "Visualizations"), (self.history_tab, "History"), (self.about_tab, "About")]: self.tabs.addTab(widget, label)
        self._build_trace_tab(); self._build_tlb_tab(); self._build_memory_tab(); self._build_performance_tab(); self._build_visual_tab(); self._build_history_tab(); self._build_about_tab()

    def _config(self) -> dict:
        return {"address_space": self.address_space.value(), "page_size": self.page_size.value(), "num_frames": self.num_frames.value(), "tlb_capacity": self.tlb_capacity.value(), "policy": self.policy.currentText(), "tlb_lookup_ns": self.tlb_lookup.value(), "memory_access_ns": self.memory_access.value(), "num_addresses": self.num_addresses.value(), "seed": self.seed.value()}

    def _validate(self) -> bool:
        try: validate_address_space(self.address_space.value(), self.page_size.value())
        except ValueError as exc: QMessageBox.warning(self, "Invalid configuration", str(exc)); return False
        return True

    def generate(self) -> None:
        if not self._validate(): return
        self.addresses = generate_addresses(self.num_addresses.value(), self.address_space.value(), self.page_size.value(), self.seed.value()); self.config_status.setText(f"Generated {len(self.addresses)} valid addresses."); self.statusBar().showMessage("Address sequence generated.")

    def use_custom_addresses(self) -> None:
        try: self.addresses = parse_manual_addresses(self.manual_addresses.text(), self.address_space.value())
        except ValueError as exc: QMessageBox.warning(self, "Invalid addresses", str(exc)); return
        self.config_status.setText(f"Loaded {len(self.addresses)} custom addresses."); self.statusBar().showMessage("Custom address sequence loaded.")

    def run(self) -> None:
        if not self._validate(): return
        if not self.addresses: self.generate()
        try: self.result = run_simulation(self._config(), self.addresses)
        except (ValueError, KeyError) as exc: QMessageBox.critical(self, "Simulation error", str(exc)); return
        self.history.append(self.result); self._refresh_all(); self.statusBar().showMessage("Simulation completed successfully.")

    def reset(self) -> None:
        self.addresses = []; self.result = None; self.history = []; self._clear_all(); self.config_status.setText("Settings are applied when you run a simulation."); self.statusBar().showMessage("Simulation reset.")

    def _clear_all(self) -> None:
        for value in self.metric_values: value.setText("—")
        for table in (self.trace_table, self.tlb_table, self.page_table_widget, self.frame_table_widget, self.performance_table): table.clearContents(); table.setRowCount(0)
        self.history_list.clear(); self.visual_access.setRange(1, 1); self.tlb_info.setText("No simulation yet."); self.performance_text.clear()

    def _table(self, parent: QWidget) -> QTableWidget:
        table = QTableWidget(parent); table.setAlternatingRowColors(True); table.setEditTriggers(QTableWidget.NoEditTriggers); table.setSelectionBehavior(QTableWidget.SelectRows); table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding); table.horizontalHeader().setStretchLastSection(True); return table

    def _populate(self, table: QTableWidget, df: pd.DataFrame) -> None:
        table.clear(); table.setColumnCount(len(df.columns)); table.setHorizontalHeaderLabels([str(column) for column in df.columns]); table.setRowCount(len(df))
        for row, values in enumerate(df.itertuples(index=False, name=None)):
            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value)); text_value = str(value)
                if text_value == "Page Fault": item.setForeground(QColor(RED))
                elif text_value in {"Hit", "Translated", "Occupied"}: item.setForeground(QColor(GREEN))
                table.setItem(row, column, item)
        table.resizeColumnsToContents(); table.horizontalHeader().setStretchLastSection(True)

    def _build_trace_tab(self) -> None:
        layout = QVBoxLayout(self.trace_tab); layout.setContentsMargins(12, 12, 12, 12); self.trace_table = self._table(self.trace_tab); layout.addWidget(self.trace_table, 1); button = QPushButton("Download Trace CSV"); button.clicked.connect(lambda: self._save_df(self.result.trace if self.result else None, "translation_trace.csv")); layout.addWidget(button, 0, Qt.AlignLeft)

    def _build_tlb_tab(self) -> None:
        layout = QVBoxLayout(self.tlb_tab); layout.setContentsMargins(12, 12, 12, 12); self.tlb_info = QLabel("No simulation yet."); self.tlb_info.setStyleSheet(f"color: {SECONDARY}; padding-bottom: 6px;"); layout.addWidget(self.tlb_info); self.tlb_table = self._table(self.tlb_tab); layout.addWidget(self.tlb_table, 1)

    def _build_memory_tab(self) -> None:
        layout = QHBoxLayout(self.memory_tab); layout.setContentsMargins(12, 12, 12, 12); self.page_table_widget = self._table(self.memory_tab); self.frame_table_widget = self._table(self.memory_tab); page_card = QGroupBox("Page Table"); page_layout = QVBoxLayout(page_card); page_layout.addWidget(self.page_table_widget); frame_card = QGroupBox("Frame Table"); frame_layout = QVBoxLayout(frame_card); frame_layout.addWidget(self.frame_table_widget); layout.addWidget(page_card, 1); layout.addWidget(frame_card, 1)

    def _build_performance_tab(self) -> None:
        layout = QVBoxLayout(self.performance_tab); layout.setContentsMargins(12, 12, 12, 12); self.performance_text = QTextEdit(); self.performance_text.setReadOnly(True); self.performance_text.setMaximumHeight(150); layout.addWidget(self.performance_text); self.performance_table = self._table(self.performance_tab); layout.addWidget(self.performance_table, 1); button = QPushButton("Download Statistics CSV"); button.clicked.connect(lambda: self._save_df(self.result.stats_dataframe() if self.result else None, "simulation_statistics.csv")); layout.addWidget(button, 0, Qt.AlignLeft)

    def _build_visual_tab(self) -> None:
        layout = QVBoxLayout(self.visual_tab); layout.setContentsMargins(8, 8, 8, 8); layout.setSpacing(8)
        toolbar = QHBoxLayout(); toolbar.addWidget(QLabel("Inspect memory access:")); self.visual_access = QSpinBox(); self.visual_access.setRange(1, 1); self.visual_access.setMinimumWidth(90); self.visual_access.valueChanged.connect(self._refresh_visuals); toolbar.addWidget(self.visual_access); self.selected_label = QLabel("Run a simulation to inspect the translation path."); self.selected_label.setWordWrap(True); self.selected_label.setStyleSheet(f"color: {SECONDARY};"); toolbar.addWidget(self.selected_label, 1); layout.addLayout(toolbar)
        self.visual_content = ResponsiveContentWidget(self._relayout_visualizations); self.visual_content.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred); self.visual_layout = QGridLayout(self.visual_content); self.visual_layout.setContentsMargins(2, 2, 2, 2); self.visual_layout.setHorizontalSpacing(10); self.visual_layout.setVerticalSpacing(10)
        self.visual_layout.setColumnStretch(0, 1); self.visual_layout.setColumnStretch(1, 1)
        self._visual_grid_wide: bool | None = None
        layout.addWidget(self.visual_content, 1)
        # Create each visualization once. Data changes update the existing
        # widget/canvas instead of rebuilding the dashboard on every access.
        self.flow_widget = make_flow_plot()
        self.outcome_widget = make_outcome_chart()
        self.performance_widget = make_performance_chart()
        self.mapping_widget = make_mapping_plot()
        self.tlb_widget = make_tlb_plot()
        self.flow_section = self._visual_section("1 · Virtual Address to Physical Address Flow", self.flow_widget, 220)
        self.outcome_section = self._visual_section("2 · TLB Hit / Miss", self.outcome_widget, 300)
        self.performance_section = self._visual_section("3 · Analytical Translation Time", self.performance_widget, 300)
        self.mapping_section = self._visual_section("4 · Virtual Page to Physical Frame Mapping", self.mapping_widget, 340)
        self.tlb_section = self._visual_section("5 · TLB Cache and FIFO / LRU Replacement Activity", self.tlb_widget, 340)
        self.visual_layout.addWidget(self.flow_section, 0, 0, 1, 2)
        self.visual_layout.addWidget(self.outcome_section, 1, 0)
        self.visual_layout.addWidget(self.performance_section, 1, 1)
        self.visual_layout.addWidget(self.mapping_section, 2, 0)
        self.visual_layout.addWidget(self.tlb_section, 2, 1)
        self._relayout_visualizations(self.visual_tab.width())
        self._install_visual_wheel_forwarding()

    def _install_visual_wheel_forwarding(self) -> None:
        for chart in (self.flow_widget, self.outcome_widget, self.performance_widget, self.mapping_widget, self.tlb_widget):
            chart.installEventFilter(self)
            for child in chart.findChildren(QWidget):
                child.installEventFilter(self)

    def eventFilter(self, watched, event) -> bool:
        if watched is not self.right_scroll and event.type() == QEvent.Wheel and hasattr(self, "right_scroll"):
            delta = event.angleDelta().y()
            if delta:
                bar = self.right_scroll.verticalScrollBar()
                bar.setValue(bar.value() - delta)
                event.accept()
                return True
        return super().eventFilter(watched, event)

    def _build_history_tab(self) -> None:
        layout = QVBoxLayout(self.history_tab); layout.setContentsMargins(12, 12, 12, 12); intro = QLabel("Completed simulation runs are kept for comparison during this session."); intro.setWordWrap(True); intro.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred); intro.setStyleSheet(f"color: {SECONDARY};"); layout.addWidget(intro); self.history_list = QListWidget(); layout.addWidget(self.history_list, 1)

    def _build_about_tab(self) -> None:
        layout = QVBoxLayout(self.about_tab); layout.setContentsMargins(12, 12, 12, 12); text = QTextEdit(); text.setReadOnly(True); text.setHtml(f"<h2 style='color:{TEAL}'>About the simulator</h2><p style='color:{TEXT}'>This native desktop application simulates virtual-to-physical translation using a single-level page table and a configurable LRU/FIFO TLB.</p><p style='color:{TEXT}'><b>TLB hit:</b> the translation is found in the cache. <b>TLB miss:</b> the page table is consulted. <b>Page fault:</b> the page-table entry is invalid. Analytical EAT uses hit = T + M and miss = T + 2M.</p>"); layout.addWidget(text, 1)

    def _refresh_all(self) -> None:
        if not self.result: return
        metrics = self.result.performance
        for label, value in zip(self.metric_values, [str(metrics.total_accesses), str(metrics.hits), str(metrics.misses), f"{metrics.hit_ratio:.1%}", f"{metrics.with_tlb_ns:.2f} ns", f"{metrics.improvement_percent:.1f}%"]): label.setText(value)
        self._populate(self.trace_table, self.result.trace); self._populate(self.tlb_table, self.result.tlb.to_dataframe()); self._populate(self.page_table_widget, self.result.page_table.to_dataframe()); self._populate(self.frame_table_widget, self.result.frame_table.to_dataframe()); self._populate(self.performance_table, self.result.stats_dataframe())
        self.tlb_info.setText(f"Policy: {self.result.tlb.policy}  ·  Capacity: {self.result.tlb.capacity}  ·  Hits: {self.result.tlb.hits}  ·  Misses: {self.result.tlb.misses}  ·  Replacements: {self.result.tlb.replacements}")
        self.performance_text.setHtml(f"<h3 style='color:{TEAL}'>Performance comparison</h3><p style='color:{TEXT}'>With TLB: <b>{metrics.with_tlb_ns:.2f} ns/access</b><br>Without TLB: <b>{metrics.without_tlb_ns:.2f} ns/access</b><br>Time saved: <b>{metrics.time_saved_ns:.2f} ns/access</b><br>Improvement: <b>{metrics.improvement_percent:.2f}%</b></p>")
        self.visual_access.setRange(1, len(self.result.trace)); self.visual_access.setValue(1); self.history_list.addItem(f"Run {len(self.history)}  ·  {len(self.result.addresses)} accesses  ·  hit ratio {metrics.hit_ratio:.1%}  ·  {self.result.tlb.policy}"); self._refresh_visuals()

    def _visual_section(self, title: str, widget: QWidget, minimum_height: int) -> QGroupBox:
        section = QGroupBox(title); section.setMinimumHeight(minimum_height); section.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred); section_layout = QVBoxLayout(section); section_layout.setContentsMargins(10, 20, 10, 10); section_layout.addWidget(widget); return section

    def _relayout_visualizations(self, available_width: int) -> None:
        if not hasattr(self, "visual_layout"):
            return
        wide = available_width >= 820
        if self._visual_grid_wide is wide:
            return
        self._visual_grid_wide = wide
        self.visual_layout.removeWidget(self.flow_section)
        self.visual_layout.removeWidget(self.outcome_section)
        self.visual_layout.removeWidget(self.performance_section)
        self.visual_layout.removeWidget(self.mapping_section)
        self.visual_layout.removeWidget(self.tlb_section)
        self.visual_layout.addWidget(self.flow_section, 0, 0, 1, 2 if wide else 1)
        if wide:
            self.visual_layout.addWidget(self.outcome_section, 1, 0)
            self.visual_layout.addWidget(self.performance_section, 1, 1)
            self.visual_layout.addWidget(self.mapping_section, 2, 0)
            self.visual_layout.addWidget(self.tlb_section, 2, 1)
        else:
            self.visual_layout.addWidget(self.outcome_section, 1, 0)
            self.visual_layout.addWidget(self.performance_section, 2, 0)
            self.visual_layout.addWidget(self.mapping_section, 3, 0)
            self.visual_layout.addWidget(self.tlb_section, 4, 0)
        self.visual_layout.setColumnStretch(0, 1)
        self.visual_layout.setColumnStretch(1, 1 if wide else 0)
        grid_height = (220 + 300 + 340 + 24) if wide else (220 + 300 + 300 + 340 + 340 + 44)
        self.visual_content.setMinimumHeight(grid_height)
        self.visual_tab.setMinimumHeight(max(700, grid_height + 72))

    def _refresh_visuals(self) -> None:
        if not self.result: return
        selected = self.result.trace.iloc[self.visual_access.value() - 1].to_dict(); self.selected_label.setText(f"VA {selected['virtual_address']}  ·  VPN {selected['vpn']}  ·  {selected['status']}")
        self.flow_widget.update(selected)
        self.outcome_widget.update(self.result.performance)
        self.performance_widget.update(self.result.performance)
        self.mapping_widget.set_mapping(
            self.result.page_table,
            self.result.frame_table,
            selected_vpn=selected["vpn"],
            changed_vpn=selected.get("tlb_inserted_vpn"),
        )
        self.tlb_widget.update(self.result.tlb, selected)

    def _save_df(self, df: pd.DataFrame | None, default_name: str) -> None:
        if df is None: return
        path, _ = QFileDialog.getSaveFileName(self, "Save CSV", default_name, "CSV files (*.csv)")
        if path: df.to_csv(path, index=False)


def main() -> int:
    app = QApplication(sys.argv); app.setApplicationName("TLB Performance Simulator"); window = SimulatorWindow(); window.show(); return app.exec()


if __name__ == "__main__": sys.exit(main())
