"""TLB with LRU and FIFO replacement policies."""

from __future__ import annotations

from collections import OrderedDict, deque
from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class TLBEntry:
    vpn: int
    frame: int


class TLB:
    def __init__(self, capacity: int, policy: str = "LRU"):
        if capacity <= 0:
            raise ValueError("TLB capacity must be positive.")
        policy = policy.upper()
        if policy not in {"LRU", "FIFO"}:
            raise ValueError("TLB policy must be LRU or FIFO.")
        self.capacity, self.policy = capacity, policy
        self._entries: OrderedDict[int, int] = OrderedDict()
        self.hits = self.misses = self.replacements = 0

    def lookup(self, vpn: int) -> int | None:
        if vpn not in self._entries:
            self.misses += 1
            return None
        self.hits += 1
        frame = self._entries[vpn]
        if self.policy == "LRU":
            self._entries.move_to_end(vpn)
        return frame

    def insert(self, vpn: int, frame: int) -> int | None:
        evicted_vpn: int | None = None
        if vpn in self._entries:
            self._entries[vpn] = frame
            if self.policy == "LRU":
                self._entries.move_to_end(vpn)
            return evicted_vpn
        if len(self._entries) >= self.capacity:
            evicted_vpn, _ = self._entries.popitem(last=False)
            self.replacements += 1
        self._entries[vpn] = frame
        return evicted_vpn

    def entries(self) -> list[TLBEntry]:
        return [TLBEntry(vpn, frame) for vpn, frame in self._entries.items()]

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame([{"VPN": e.vpn, "Frame Number": e.frame, "Status": "Valid"} for e in self.entries()])
