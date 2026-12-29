# -*- coding: utf-8 -*-
"""20,000-row virtual model/view, live filter, theme switch & RSS benchmark."""
import os
import statistics
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from zgy_ui.qt import QtCore as c, QtWidgets as w
from zgy_ui.theme import THEME_IDS, apply_theme
from zgy_ui.controls import SearchField, CompactItemDelegate
from zgy_ui.motion import MotionValue
from zgy_ui.performance import quality_tier, record_frame_time, reset_performance
from tools.bench_data import p95, rss_mb


class AssetTableModel(c.QAbstractTableModel):
    HEADERS = ("Asset", "Department", "State", "Version")

    def __init__(self, count=20000, parent=None):
        super().__init__(parent)
        depts = ("Rig", "Groom", "Anim", "Layout", "CFX")
        states = ("Ready", "Cached", "Queued", "Verified")
        self._rows = [
            (f"sq{i // 200:03d}_sh{i % 200:03d}_hero_asset_{i:05d}.abc",
             depts[i % len(depts)],
             states[i % len(states)],
             f"v{(i % 24) + 1:03d}")
            for i in range(count)
        ]

    def rowCount(self, parent=c.QModelIndex()):
        return 0 if parent.isValid() else len(self._rows)

    def columnCount(self, parent=c.QModelIndex()):
        return 0 if parent.isValid() else 4

    def data(self, index, role=c.Qt.DisplayRole):
        if not index.isValid() or role != c.Qt.DisplayRole:
            return None
        return self._rows[index.row()][index.column()]

    def headerData(self, section, orientation, role=c.Qt.DisplayRole):
        if orientation == c.Qt.Horizontal and role == c.Qt.DisplayRole:
            return self.HEADERS[section]
        return None


def main():
    rows = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    app = w.QApplication.instance() or w.QApplication([])
    rss_start = rss_mb()

    t_load0 = time.perf_counter()
    root = w.QWidget()
    root.resize(900, 620)
    layout = w.QVBoxLayout(root)
    search = SearchField("筛选 20,000 条资产…")
    layout.addWidget(search)

    model = AssetTableModel(rows, root)
    proxy = c.QSortFilterProxyModel(root)
    proxy.setSourceModel(model)
    proxy.setFilterCaseSensitivity(c.Qt.CaseInsensitive)
    proxy.setFilterKeyColumn(0)
    search.textChanged.connect(proxy.setFilterFixedString)

    view = w.QTableView()
    view.setModel(proxy)
    view.setAlternatingRowColors(True)
    view.setSelectionBehavior(w.QAbstractItemView.SelectRows)
    view.verticalHeader().setVisible(False)
    view.horizontalHeader().setStretchLastSection(True)
    layout.addWidget(view, 1)

    apply_theme(root, "liquid-dark")
    root.show()
    app.processEvents()
    root.grab()
    load_ms = (time.perf_counter() - t_load0) * 1000.0
    rss_loaded = rss_mb()

    def measure_scroll(target_view, steps=60):
        bar = target_view.verticalScrollBar()
        bar.setValue(0)
        app.processEvents()
        step = max(1, bar.maximum() // steps)
        times = []
        for k in range(1, steps + 1):
            t0 = time.perf_counter()
            bar.setValue(min(bar.maximum(), k * step))
            app.processEvents()
            times.append((time.perf_counter() - t0) * 1000.0)
        return statistics.median(times), p95(times)

    # Compare default QSS delegate vs CompactItemDelegate on 20,000 rows
    default_med, default_p95 = measure_scroll(view)
    view.setItemDelegate(CompactItemDelegate(view))
    app.processEvents()
    compact_med, compact_p95 = measure_scroll(view)
    view.viewport().grab()

    # Live filter timings
    filter_times = []
    for needle in ("sh042", "sq010_sh042", ""):
        t0 = time.perf_counter()
        search.setText(needle)
        app.processEvents()
        filter_times.append((time.perf_counter() - t0) * 1000.0)

    # Theme switching across all 3 themes
    theme_times = []
    for identifier in THEME_IDS:
        t0 = time.perf_counter()
        apply_theme(root, identifier)
        app.processEvents()
        root.grab()
        theme_times.append((time.perf_counter() - t0) * 1000.0)

    # Verify adaptive degradation activates cleanly under synthetic stall pressure
    tier_steady = quality_tier(root)
    for _ in range(4):
        record_frame_time(root, 38.0)
    tier_reduced = quality_tier(root)
    for _ in range(4):
        record_frame_time(root, 58.0)
    tier_minimal = quality_tier(root)
    reset_performance(root)

    rss_end = rss_mb()
    running = sum(v.running for v in root.findChildren(MotionValue))
    print(
        f"rows={rows} dpr={root.devicePixelRatioF():.2f} load_ms={load_ms:.1f} "
        f"default_scroll_med={default_med:.2f} default_scroll_p95={default_p95:.2f} "
        f"compact_scroll_med={compact_med:.2f} compact_scroll_p95={compact_p95:.2f} "
        f"filter_max_ms={max(filter_times):.2f} theme_max_ms={max(theme_times):.2f} "
        f"tiers={tier_steady}->{tier_reduced}->{tier_minimal} "
        f"rss_start_mb={rss_start:.1f} rss_loaded_mb={rss_loaded:.1f} rss_end_mb={rss_end:.1f} "
        f"idle_running={running}"
    )
    assert tier_steady == "full" and tier_reduced == "reduced" and tier_minimal == "minimal"
    assert running == 0
    assert not app.styleSheet()
    root.close()


if __name__ == "__main__":
    main()
