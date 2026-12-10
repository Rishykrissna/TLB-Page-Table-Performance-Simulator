"""Single-level page table and configurable virtual-to-physical mappings."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class PageTableEntry:
    virtual_page: int
    physical_frame: int | None
    valid: bool


class PageTable:
    def __init__(self, num_virtual_pages: int, num_frames: int, mappings: dict[int, int] | None = None):
        if num_virtual_pages <= 0 or num_frames <= 0:
            raise ValueError("Virtual pages and physical frames must be positive.")
        self.num_virtual_pages = num_virtual_pages
        self.num_frames = num_frames
        self._entries = {vpn: PageTableEntry(vpn, None, False) for vpn in range(num_virtual_pages)}
        if mappings:
            for vpn, frame in mappings.items():
                self.map_page(vpn, frame)

    def map_page(self, virtual_page: int, physical_frame: int) -> None:
        if virtual_page not in self._entries:
            raise ValueError("Virtual page is outside the page table.")
        if physical_frame < 0 or physical_frame >= self.num_frames:
            raise ValueError("Physical frame is outside physical memory.")
        existing = next((e.virtual_page for e in self._entries.values() if e.physical_frame == physical_frame and e.valid), None)
        if existing is not None and existing != virtual_page:
            raise ValueError(f"Frame {physical_frame} is already mapped to VPN {existing}.")
        self._entries[virtual_page] = PageTableEntry(virtual_page, physical_frame, True)

    def unmap_page(self, virtual_page: int) -> None:
        if virtual_page not in self._entries:
            raise ValueError("Virtual page is outside the page table.")
        self._entries[virtual_page] = PageTableEntry(virtual_page, None, False)

    def lookup(self, virtual_page: int) -> PageTableEntry:
        if virtual_page not in self._entries:
            raise ValueError("Virtual page is outside the page table.")
        return self._entries[virtual_page]

    def entries(self) -> list[PageTableEntry]:
        return list(self._entries.values())

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame([
            {"Virtual Page": e.virtual_page, "Physical Frame": e.physical_frame if e.valid else "—", "Valid": e.valid}
            for e in self.entries()
        ])
