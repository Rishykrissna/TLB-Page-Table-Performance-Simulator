"""Address translation engine with trace records and page-fault handling."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import pandas as pd

from .address_generator import decompose_address, validate_virtual_address
from .page_table import PageTable
from .tlb import TLB


@dataclass(frozen=True)
class TranslationResult:
    access: int
    virtual_address: int
    vpn: int
    offset: int
    tlb_result: str
    page_table_accessed: bool
    frame: int | None
    physical_address: int | None
    status: str
    tlb_evicted_vpn: int | None = None
    tlb_inserted_vpn: int | None = None


class AddressTranslator:
    def __init__(self, address_space: int, page_size: int, page_table: PageTable, tlb: TLB):
        self.address_space, self.page_size = address_space, page_size
        self.page_table, self.tlb = page_table, tlb
        self.trace: list[TranslationResult] = []

    def translate(self, virtual_address: int) -> TranslationResult:
        validate_virtual_address(virtual_address, self.address_space)
        vpn, offset = decompose_address(virtual_address, self.page_size)
        access = len(self.trace) + 1
        frame = self.tlb.lookup(vpn)
        if frame is not None:
            result = TranslationResult(access, virtual_address, vpn, offset, "Hit", False, frame, frame * self.page_size + offset, "Translated")
        else:
            entry = self.page_table.lookup(vpn)
            if not entry.valid or entry.physical_frame is None:
                result = TranslationResult(access, virtual_address, vpn, offset, "Miss", True, None, None, "Page Fault")
            else:
                frame = entry.physical_frame
                evicted_vpn = self.tlb.insert(vpn, frame)
                result = TranslationResult(
                    access, virtual_address, vpn, offset, "Miss", True,
                    frame, frame * self.page_size + offset, "Translated",
                    tlb_evicted_vpn=evicted_vpn, tlb_inserted_vpn=vpn,
                )
        self.trace.append(result)
        return result

    def run(self, addresses: list[int]) -> list[TranslationResult]:
        return [self.translate(address) for address in addresses]

    def trace_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame([asdict(item) for item in self.trace])
