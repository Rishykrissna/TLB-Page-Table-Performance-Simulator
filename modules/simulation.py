"""High-level orchestration for reproducible simulator runs."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import pandas as pd

from .address_generator import generate_addresses
from .address_translator import AddressTranslator
from .frame_table import FrameTable
from .page_table import PageTable
from .performance import PerformanceMetrics, calculate_performance
from .tlb import TLB


@dataclass
class SimulationResult:
    config: dict
    addresses: list[int]
    translator: AddressTranslator
    page_table: PageTable
    frame_table: FrameTable
    tlb: TLB
    performance: PerformanceMetrics

    @property
    def trace(self) -> pd.DataFrame:
        return self.translator.trace_dataframe()

    def stats_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame([asdict(self.performance)])


def build_default_mapping(num_virtual_pages: int, num_frames: int) -> dict[int, int]:
    """Build a deterministic resident-page mapping without reusing frames.

    The default workload intentionally leaves every third VPN invalid so page
    faults remain visible.  Physical frames are allocated sequentially to the
    valid candidate pages and allocation stops once physical memory is full.
    Any remaining virtual pages stay invalid rather than aliasing an occupied
    frame.
    """
    mapping: dict[int, int] = {}
    next_frame = 0
    for vpn in range(num_virtual_pages):
        if vpn % 3 == 2:
            continue
        if next_frame >= num_frames:
            break
        mapping[vpn] = next_frame
        next_frame += 1
    return mapping


def run_simulation(config: dict, addresses: list[int] | None = None) -> SimulationResult:
    address_space = int(config["address_space"])
    page_size = int(config["page_size"])
    num_frames = int(config["num_frames"])
    num_pages = address_space // page_size
    page_table = PageTable(num_pages, num_frames, build_default_mapping(num_pages, num_frames))
    frame_table = FrameTable(num_frames)
    frame_table.sync_from_page_table(page_table)
    tlb = TLB(int(config["tlb_capacity"]), config["policy"])
    translator = AddressTranslator(address_space, page_size, page_table, tlb)
    addresses = addresses if addresses is not None else generate_addresses(int(config["num_addresses"]), address_space, page_size, config.get("seed"))
    translator.run(addresses)
    performance = calculate_performance(len(addresses), tlb.hits, float(config["tlb_lookup_ns"]), float(config["memory_access_ns"]))
    return SimulationResult(config, addresses, translator, page_table, frame_table, tlb, performance)
