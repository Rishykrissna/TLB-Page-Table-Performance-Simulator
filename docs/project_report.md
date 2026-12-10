# TLB and Page Table Performance Simulator — Project Report

## 1. Title

**TLB and Page Table Performance Simulator**

## 2. Abstract

This project implements an interactive PySide6 desktop simulator for virtual-memory address translation. It models a single-level page table, a configurable TLB with LRU or FIFO replacement, physical-frame occupancy, page faults, detailed translation traces, and analytical effective access time (EAT).

## 3. Introduction and Problem Statement

Virtual-to-physical translation normally requires a page-table lookup before memory can be accessed. A TLB caches recent translations, reducing average translation cost. The simulator makes this difference observable for an undergraduate Memory Hierarchy & Virtual Memory demonstration.

## 4. Objectives

- Decompose virtual addresses into VPN and offset.
- Simulate valid/invalid page-table entries and physical-frame mappings.
- Track real TLB hits, misses, and replacement events.
- Distinguish TLB misses from page faults.
- Compare analytical access time with and without a TLB.

## 5. Requirements

The application uses Python, PySide6, PyQtGraph, Pandas, Matplotlib, and pytest. It runs as a native Windows desktop application with no browser or web server required.

## 6. Theoretical Background

For page size `P`, `VPN = VA // P`, `offset = VA % P`, and `PA = frame × P + offset`. A TLB hit uses `T + M`; a TLB miss for a valid page uses `T + 2M`. Invalid page-table entries produce page faults.

## 7. System Architecture and Methodology

The pipeline is: address generation → decomposition → TLB lookup → page-table lookup on miss → frame identification → physical-address generation → performance analysis. The reusable implementation is separated from the PySide6 UI in `modules/`.

## 8. Implementation

`address_generator.py` validates and decomposes addresses. `page_table.py` and `frame_table.py` maintain consistent mappings. `tlb.py` implements ordered LRU/FIFO behavior. `address_translator.py` records every access. `performance.py` applies the EAT formula. `simulation.py` composes these components for a run.

## 9. Test Cases

Automated pytest tests cover first access misses, repeated-access hits, invalid pages, LRU/FIFO capacity behavior, mapping validation, address validation, and performance formulas. The final run executed **10 tests: 10 passed**.

## 10. Reproducible Sample Output

The following is from `data/sample_workload.json` with address space 64, page size 16, four frames, TLB capacity 2, LRU, `T=10 ns`, and `M=100 ns`. The mapping policy leaves VPN 2 invalid.

| Access | VA | VPN | Result | Status |
|---:|---:|---:|---|---|
| 1 | 3 | 0 | Miss | Translated |
| 2 | 19 | 1 | Miss | Translated |
| 3 | 3 | 0 | Hit | Translated |
| 4 | 35 | 2 | Miss | Page Fault |
| 5 | 19 | 1 | Hit | Translated |
| 6 | 3 | 0 | Hit | Translated |
| 7 | 51 | 3 | Miss | Translated |

This run has 3 hits, 4 misses, a 42.86% hit ratio, analytical EAT of 167.14 ns, and no-TLB time of 200 ns. The calculated saving is 32.86 ns/access, or 16.43%.

## 11. Results and Discussion

Repeated accesses to VPNs still resident in the TLB avoid page-table access. The invalid VPN demonstrates why a TLB miss and a page fault are different: the first means “not cached,” while the second means “not valid in the page table.”

## 12. Limitations

The model is single-level, uses fixed mappings, does not simulate page loading or disk I/O, and uses analytical timing assumptions. It does not claim that Python wall-clock time equals memory-system time.

## 13. Conclusion and Future Enhancements

The simulator provides a working, inspectable demonstration of TLB behavior and performance. Future work could add multi-level page tables, demand paging, configurable mapping editors, dirty/reference bits, and exportable charts.

## 14. References

1. Abraham Silberschatz, Peter B. Galvin, Greg Gagne, *Operating System Concepts*, Virtual Memory chapter.
2. David A. Patterson and John L. Hennessy, *Computer Organization and Design*, Memory Hierarchy chapter.
