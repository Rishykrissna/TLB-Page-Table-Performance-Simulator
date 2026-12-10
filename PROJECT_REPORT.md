# TLB and Page Table Performance Simulator

## Project Report

### 1. Introduction

Virtual memory lets an operating system give processes a logical address space while managing access to physical memory. To translate a virtual address, the system uses a page table. A Translation Lookaside Buffer (TLB) caches recent page-table translations so that repeated translations can be completed with less overhead.

This project is a Python-based application for simulating and studying TLB and page-table performance. It provides an educational setting for observing how address translation and TLB behavior affect memory-access performance.

### 2. Project Objectives

- Demonstrate the relationship between virtual addresses, page tables, and physical memory.
- Model TLB lookups and the effect of cached translations.
- Help users reason about TLB hits, misses, and the additional work associated with a miss.
- Provide a practical basis for comparing memory-translation behavior under configurable simulation inputs.

### 3. Background

A virtual address is divided into a virtual page number and an offset. The page table maps the virtual page number to a physical frame number; the offset identifies the byte within that page. A TLB stores a subset of these page-to-frame mappings.

On a TLB hit, the translation is found in the TLB. On a TLB miss, the translation must be looked up through the page table and may then be cached in the TLB. The precise timing model depends on the simulator's configured assumptions. A common simplified model is:

```text
Effective access time = hit ratio × hit time + miss ratio × miss time
```

For a simplified single-level page-table model in which a miss requires one page-table memory access before the data access:

```text
EAT = h × (T + M) + (1 − h) × (T + 2M)
```

where `h` is the TLB hit ratio, `T` is TLB lookup time, and `M` is main-memory access time. This formula is an explanatory model; actual results depend on the assumptions implemented by the application.

### 4. Application Overview

The repository describes the application as a Python-based virtual-memory and TLB performance simulation application. Its visible top-level contents include `app.py`, `README.md`, and the `assets`, `data`, `docs`, `modules`, and `tests` directories. These names suggest a separated application, supporting modules, resources, documentation, and test data structure; implementation details should be taken from the corresponding source files.

The simulator is intended to make the translation process and its performance implications easier to understand. A typical simulation evaluates a sequence of virtual-memory references, tracks translation behavior, and reports performance measures derived from the selected workload and timing assumptions.

### 5. Expected Inputs and Outputs

Inputs for a TLB and page-table simulation commonly include the memory-reference sequence, page and frame configuration, TLB capacity, and the timing assumptions used to estimate access cost. The specific input controls and defaults are defined by the application itself.

Useful outputs for interpreting a run include the translation outcome for each reference, aggregate TLB hits and misses, hit and miss ratios, and an estimated effective access time where supported. These values help explain how the chosen workload and configuration influence translation performance.

### 6. Significance

The project connects operating-systems concepts to observable behavior. By changing the workload or TLB configuration and comparing results, learners can investigate locality, caching, and the cost of page-table access. It can be used as a teaching aid or as a small experimental environment for virtual-memory performance concepts.

### 7. Scope and Assumptions

This is a simulation and educational tool. Its results represent the model and assumptions used in the application; they should not be interpreted as measurements of a particular physical processor or operating system unless the simulator explicitly models those details.

The effective-access-time equation above assumes a simplified page-table walk with one additional memory access on a TLB miss. Multi-level page tables, page faults, caches, concurrency, and architecture-specific translation behavior can change real-world costs and may fall outside the simulator's scope.

### 8. Conclusion

The TLB and Page Table Performance Simulator provides a Python-based way to explore virtual-address translation and the performance role of the TLB. By making translation behavior measurable, it supports a clearer understanding of how caching page-table entries can reduce memory-access overhead.

---

**Repository:** [Rishykkrissna/TLB-Page-Table-Performance-Simulator](https://github.com/Rishykkrissna/TLB-Page-Table-Performance-Simulator)
