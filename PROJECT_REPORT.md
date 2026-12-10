# TLB and Page Table Performance Simulator

**Student author:** RISHY KRISSNA S

## Abstract

This project implements an interactive desktop simulator for virtual-memory address translation. It models a single-level page table, a configurable Translation Lookaside Buffer (TLB), Least Recently Used (LRU) and First In First Out (FIFO) replacement, physical-frame mappings, invalid pages, and page faults. The PySide6 interface presents translation traces, memory tables, TLB state, visualizations, and analytical performance measures. A reproducible workload demonstrates how repeated references become TLB hits and how an invalid page produces a page fault.

## 1. Introduction and Problem Statement

A process uses virtual addresses while the operating system maps virtual pages to physical frames. Without a TLB, a memory reference can require one memory access to consult the page table and another to fetch the requested data. A TLB stores recently used virtual-page-to-frame translations so that a hit can avoid the page-table access. This simulator makes the translation path visible and shows how workload order, TLB capacity, and replacement policy affect the results.

A TLB miss and a page fault are different outcomes. A miss means the requested translation is not currently cached. The page table must then be checked. If its entry is valid, the translation can be inserted into the TLB. If the entry is invalid, the simulation records a page fault. The translation trace makes this distinction explicit.

## 2. Objectives and Scope

- Decompose virtual addresses into a virtual page number (VPN) and page offset.
- Translate valid virtual pages through a page table into physical frames.
- Record TLB hits, misses, evictions, and page faults for each reference.
- Compare LRU and FIFO behavior when the TLB reaches capacity.
- Calculate analytical effective access time (EAT) with and without a TLB.
- Present the process with an interactive desktop interface and visual summaries.

The application is an educational simulation. It uses a single-level page table, fixed mappings, and an analytical timing model. It does not model disk I/O, demand paging, a multi-level page-table walk, or the physical execution time of Python code.

## 3. Theoretical Background

For page size `P` and virtual address `VA`, the address decomposition is:

```text
VPN = floor(VA / P)
offset = VA mod P
PA = physical_frame × P + offset
```

The page table maps a valid VPN to a physical frame. The offset is preserved during translation because virtual pages and physical frames have the same size.

Let `T` be the TLB lookup time, `M` the main-memory access time, and `H` the measured TLB hit ratio. Under the simulator's simplified assumptions, a hit costs `T + M`; a miss to a valid page costs `T + 2M` because it includes a page-table access and a data access. The effective access time is:

```text
EAT = H(T + M) + (1 − H)(T + 2M)
```

Without a TLB, the comparison baseline is `2M`. These results are analytical nanoseconds based on configured parameters, not stopwatch measurements of the application or measurements from a physical processor.

## 4. System Architecture

The simulation pipeline starts with an address sequence, validates and decomposes each address, checks the TLB, and consults the page table only on a miss. A valid mapping produces a physical frame and address and may update the TLB. An invalid mapping produces a page fault. The performance module aggregates hits and computes EAT from the observed hit ratio.

![System architecture for address translation and performance analysis](assets/architecture.png)

*Figure 1. Address generation, decomposition, TLB lookup, page-table handling, and performance analysis.*

## 5. Software Design and Modules

The project separates reusable simulation logic from the PySide6 user interface. This makes the address and memory models easier to inspect and test independently.

| Module | Responsibility |
| --- | --- |
| `address_generator.py` | Validates virtual addresses, decomposes addresses, and supports generated or manually entered sequences. |
| `page_table.py` | Stores virtual-page-to-frame mappings and represents invalid entries. |
| `frame_table.py` | Tracks physical-frame occupancy and checks mapping consistency. |
| `tlb.py` | Stores cached translations and applies LRU or FIFO eviction when capacity is reached. |
| `address_translator.py` | Runs each translation and records the result of every memory reference. |
| `simulation.py` | Combines configuration, page table, TLB, address sequence, and translation results into a run. |
| `performance.py` | Calculates hit ratio, effective access time, time saved, and percentage improvement. |
| `app.py` | Builds the desktop interface, controls, result tabs, charts, history, and visual monitors. |

## 6. Translation and Replacement Method

1. Validate the address space, page size, and each virtual address.
2. Compute the VPN and offset from the virtual address.
3. Search the TLB. On a hit, use the cached frame and record a hit.
4. On a miss, consult the page table. An invalid entry is recorded as a page fault; a valid entry supplies the frame and is inserted into the TLB.
5. When a full TLB needs a new entry, LRU removes the entry unused for the longest time. FIFO removes the entry inserted earliest, even if it was accessed recently.
6. Compute the hit ratio and analytical performance measures after processing the sequence.

The policies react differently to reuse. LRU updates recency on a hit, while FIFO preserves insertion order. A workload with repeated references can therefore produce different eviction patterns when the TLB is small.

## 7. Application Interface

The desktop window exposes the address-space size, page size, physical-frame count, TLB capacity, replacement policy, TLB lookup time, memory access time, address count, and random seed. Users can generate an address sequence or provide a custom sequence, then run or reset the simulation. Summary cards show accesses, hits, misses, hit ratio, EAT with a TLB, and performance improvement.

Tabs provide a translation trace, TLB monitor, memory tables, performance comparison, visualizations, run history, and an About panel. The visual flow links a selected virtual address to its decomposition, TLB result, page-table lookup, frame, and resulting physical address or page fault.

![Simulator dashboard](layout_final_150.png)

*Figure 2. Application controls, summary metrics, translation flow, and performance charts.*

## 8. Testing and Verification

The project includes automated tests for reproducible address generation and validation, page-table mappings, frame uniqueness, TLB replacement behavior, translation hits and page faults, performance formulas, and visualization output. The project documentation records a test run of 10 tests with all 10 passing. These tests check simulation logic and selected presentation data; they do not establish that the analytical assumptions match every real computer architecture.

## 9. Sample Workload and Results

The bundled sample workload uses an address space of 64 bytes, page size 16 bytes, four physical frames, TLB capacity two, LRU replacement, `T = 10 ns`, and `M = 100 ns`. The mapping policy leaves VPN 2 invalid. The sample references produce this trace:

| Access | VA | VPN | Offset | TLB result | Page status |
| ---: | ---: | ---: | ---: | --- | --- |
| 1 | 3 | 0 | 3 | Miss | Translated |
| 2 | 19 | 1 | 3 | Miss | Translated |
| 3 | 3 | 0 | 3 | Hit | Translated |
| 4 | 35 | 2 | 3 | Miss | Page fault |
| 5 | 19 | 1 | 3 | Hit | Translated |
| 6 | 3 | 0 | 3 | Hit | Translated |
| 7 | 51 | 3 | 3 | Miss | Translated |

The run contains 3 hits and 4 misses, giving `H = 3/7 = 42.86%`. With the stated timing model, EAT is `167.14 ns` per access. The no-TLB baseline is `2M = 200 ns`. The model therefore estimates a saving of `32.86 ns` per access, or `16.43%`, for this workload and configuration. Access 4 is a miss followed by a page fault because VPN 2 is invalid; it is not counted as a successful translation.

![Virtual-page mapping and TLB replacement visualization](visual_bottom_1280_final.png)

*Figure 3. Virtual-page-to-frame mappings and the current TLB replacement state.*

## 10. Results and Discussion

The sample demonstrates locality: references to VPN 0 and VPN 1 repeat while their entries remain in the TLB, so later references hit. The invalid VPN 2 demonstrates that a miss triggers a page-table check and may end in a page fault. Changing TLB capacity, replacement policy, or address order can change the hit ratio and therefore the EAT estimate.

The charts and mapping view complement the numeric summary. They connect aggregate performance to individual translation events and to the current TLB and frame state. The reported improvement belongs only to the sample configuration; it is not a general guarantee for all workloads.

## 11. Limitations and Assumptions

- The page table is single-level, and the simulation uses fixed page-to-frame mappings.
- Page faults are identified, but the application does not load pages from disk or simulate demand paging.
- The access-time model assumes one page-table memory access on a TLB miss and does not model multi-level walks, caches, concurrency, or architecture-specific behavior.
- Performance figures are analytical values from configured `T` and `M` parameters, not hardware measurements or Python execution timings.

## 12. Conclusion and Future Enhancements

The TLB and Page Table Performance Simulator provides an interactive way to study virtual-address translation, page-table mappings, TLB hits and misses, replacement policies, page faults, and effective access time. Its trace and visualizations connect each outcome to the underlying address and mapping state. The sample run shows how repeated translations can reduce estimated access cost under the selected assumptions.

Possible extensions include multi-level page tables, demand paging, configurable mapping editors, valid/reference/dirty bits, additional replacement policies, and exportable trace or chart reports.

## References

1. Abraham Silberschatz, Peter B. Galvin, and Greg Gagne, *Operating System Concepts*, chapter on virtual memory.
2. David A. Patterson and John L. Hennessy, *Computer Organization and Design*, chapter on the memory hierarchy.
