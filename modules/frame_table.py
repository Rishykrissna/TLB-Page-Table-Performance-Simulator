"""Physical frame occupancy derived from page-table mappings."""

from __future__ import annotations

import pandas as pd

from .page_table import PageTable


class FrameTable:
    def __init__(self, num_frames: int):
        if num_frames <= 0:
            raise ValueError("Number of frames must be positive.")
        self.num_frames = num_frames
        self._vpn_by_frame: list[int | None] = [None] * num_frames

    def sync_from_page_table(self, page_table: PageTable) -> None:
        self._vpn_by_frame = [None] * self.num_frames
        for entry in page_table.entries():
            if entry.valid and entry.physical_frame is not None:
                if self._vpn_by_frame[entry.physical_frame] is not None:
                    raise ValueError(
                        f"Frame {entry.physical_frame} is assigned to multiple virtual pages."
                    )
                self._vpn_by_frame[entry.physical_frame] = entry.virtual_page

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame([
            {"Physical Frame": frame, "Virtual Page": vpn if vpn is not None else "—", "Status": "Occupied" if vpn is not None else "Free"}
            for frame, vpn in enumerate(self._vpn_by_frame)
        ])
