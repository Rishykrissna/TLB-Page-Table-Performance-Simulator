"""Analytical performance calculations for memory translation."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PerformanceMetrics:
    total_accesses: int
    hits: int
    misses: int
    hit_ratio: float
    miss_ratio: float
    with_tlb_ns: float
    without_tlb_ns: float
    time_saved_ns: float
    improvement_percent: float


def calculate_performance(total_accesses: int, hits: int, tlb_lookup_ns: float, memory_access_ns: float) -> PerformanceMetrics:
    if total_accesses <= 0 or not 0 <= hits <= total_accesses:
        raise ValueError("Access count and hit count are invalid.")
    if tlb_lookup_ns < 0 or memory_access_ns < 0:
        raise ValueError("Timing values cannot be negative.")
    misses = total_accesses - hits
    hit_ratio = hits / total_accesses
    miss_ratio = misses / total_accesses
    average_with = hit_ratio * (tlb_lookup_ns + memory_access_ns) + miss_ratio * (tlb_lookup_ns + 2 * memory_access_ns)
    without = memory_access_ns + memory_access_ns
    saved = without - average_with
    improvement = saved / without * 100 if without else 0.0
    return PerformanceMetrics(total_accesses, hits, misses, hit_ratio, miss_ratio, average_with, without, saved, improvement)
