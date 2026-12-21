# TLB and Page Table Performance Simulator

A native desktop application for exploring virtual memory address translation and the effect of a Translation Lookaside Buffer (TLB). Configure an address space, page size, physical frames, TLB capacity, replacement policy, and analytical timing assumptions. Run generated or manually entered virtual addresses and inspect the resulting translation trace, TLB state, page table, frame table, performance metrics, and visualizations.

This project is intended as an educational simulator. Its nanosecond values come from the analytical model and are not Python execution timings or measurements of real hardware.

## Features

- PySide6 desktop interface with a dark theme and responsive layout
- Configurable virtual address space, page size, physical frame count, and TLB capacity
- Reproducible random address generation using a configurable seed
- Manually entered address sequences, including decimal and `0x` hexadecimal values
- Address decomposition into virtual page number (VPN) and page offset
- Single-level page-table lookup with valid and invalid entries
- TLB hit and miss tracking
- Least Recently Used (LRU) and First In First Out (FIFO) TLB replacement policies
- Physical-address calculation for translated accesses
- Explicit page-fault results for invalid virtual-page mappings
- Analytical effective access time (EAT), time saved, and improvement percentage
- Translation trace, TLB monitor, page table, frame table, and performance tables
- Flow, outcome, mapping, TLB, and performance visualizations
- Run history during the current application session
- CSV export for the translation trace and performance summary
- Automated pytest coverage of core simulation and visualization behavior

## Project layout

```text
TBL_Simulator/
├── app.py                         # PySide6 desktop application
├── requirements.txt               # Runtime and test dependencies
├── PROJECT_REPORT.pdf             # Formatted project report
├── README.md
├── assets/
│   ├── architecture.png
│   ├── spin-up.svg
│   └── spin-down.svg
├── data/
│   └── sample_workload.json       # Reproducible example configuration
├── docs/
│   ├── algorithm.md
│   ├── architecture.md
│   ├── project_report.md
│   └── viva_questions.md
├── modules/
│   ├── address_generator.py       # Address validation, parsing, and generation
│   ├── address_translator.py      # Per-address translation and trace records
│   ├── desktop_visualizations.py  # PySide6 visualization widgets
│   ├── frame_table.py             # Physical frame occupancy
│   ├── page_table.py              # Single-level virtual page mappings
│   ├── performance.py             # Analytical performance calculations
│   ├── simulation.py              # Component setup and run orchestration
│   ├── tlb.py                     # TLB lookup and replacement policies
│   └── visualizations.py          # Additional plotting helpers
└── tests/
    ├── test_address_generation.py
    ├── test_page_table.py
    ├── test_performance.py
    ├── test_simulation.py
    ├── test_tlb.py
    ├── test_translation.py
    └── test_visualizations.py
```

## Requirements

- Windows 10 or Windows 11 for the documented desktop workflow
- Python 3.10 or newer
- A Python installation with Tcl/Tk is not required. The interface uses PySide6.
- The packages listed in `requirements.txt`
- Optional development use of pytest for running the test suite

The application runs locally as a desktop program. It does not require a browser, web server, database, or cloud account.

## Setup

Open PowerShell in the project folder. Create and activate a virtual environment, then install the dependencies:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If the `py` launcher is unavailable, use `python` in its place. To launch without activating the environment, use the environment's interpreter directly:

```powershell
.\.venv\Scripts\python.exe app.py
```

## Start the simulator

From the project folder, run:

```powershell
python app.py
```

The application opens a desktop window. The left configuration panel contains simulation inputs and actions. The main area shows six summary cards and tabs for detailed results.

## Using the interface

### Configure a simulation

Set the following values in the **Simulation Configuration** panel:

| Setting | Meaning |
| --- | --- |
| Address space | Number of valid virtual byte addresses, from zero up to but excluding this value |
| Page size | Number of bytes in each virtual page |
| Physical frames | Number of physical memory frames available to the model |
| TLB capacity | Maximum number of cached VPN-to-frame translations |
| Replacement | TLB eviction policy, either LRU or FIFO |
| TLB lookup | Assumed TLB lookup cost, in nanoseconds |
| Memory access | Assumed memory access cost, in nanoseconds |
| Address count | Number of random addresses to generate |
| Random seed | Seed used for reproducible random address sequences |

The address space must be positive and divisible by the page size. Address and resource counts must be positive. Timing inputs cannot be negative.

### Generate or enter addresses

Select **Generate** to create a deterministic pseudo-random sequence based on the configured count, address space, page size, and seed. Running with the same values creates the same sequence.

To use a chosen sequence, enter values separated by commas or spaces in **Custom Address Sequence**, then select **Use Sequence**. Values may use decimal notation or Python-style prefixes such as `0x20`. Each value must be an integer in the range `0` through `address space - 1`. Invalid or empty sequences are rejected with an explanation.

### Run, review, and reset

Select **Run** to translate the active sequence. If no sequence has been generated or supplied, the app generates one from the current settings. Each run creates a fresh page table, frame table, and TLB. Completed runs are added to the session's **History** tab.

Select **Reset** to clear the current result, address sequence, visible tables, and in-app history. Reset does not change source files or project data files.

### Result tabs

| Tab | Contents |
| --- | --- |
| Translation Trace | One row for every address, including VA, VPN, offset, TLB result, page-table access, frame, physical address, status, and replacement details |
| TLB Monitor | Entries currently cached in the TLB after the run and the selected replacement policy |
| Memory Tables | Virtual page validity and mapping alongside physical frame occupancy |
| Performance | Hit and miss counts, ratios, analytical access times, savings, and improvement |
| Visualizations | Translation flow, result categories, page/frame mapping, TLB state, and performance views |
| History | Summary of completed runs in the current application session |
| About | Project description and model notes |

The visualization tab can show an individual access selected by its access number. Tables can be selected by row for inspection. The trace tab includes **Download Trace CSV**. The performance tab includes a CSV export for the metrics.

## Address translation model

For a virtual address `VA` and page size `P`, the simulator uses:

```text
VPN    = VA // P
Offset = VA % P
PA     = Frame * P + Offset
```

The page offset is preserved during translation. On a TLB hit, the cached frame is combined with the offset. On a TLB miss, the simulator checks the page table. A valid mapping supplies a frame and is inserted into the TLB. An invalid mapping produces a page fault and no physical address.

The default page table is deterministic. It maps candidate virtual pages to physical frames in order, leaves every third VPN invalid, and stops mapping when physical frames are exhausted. A page fault is therefore distinct from a TLB miss. A miss means a translation was absent from the TLB. The page-table lookup determines whether the virtual page is mapped.

## TLB replacement policies

- **LRU** moves a hit entry to the most recently used position. When full, the least recently used entry is evicted.
- **FIFO** keeps entries in insertion order. A hit does not change that order. When full, the earliest inserted entry is evicted.

The translation trace records the TLB result and, when applicable, which VPN was inserted or evicted. Page faults do not create valid TLB entries.

## Performance calculation

Let `T` be TLB lookup time, `M` be memory access time, and `H` be the measured TLB hit ratio for the simulated sequence. The application calculates:

```text
EAT with TLB = H * (T + M) + (1 - H) * (T + 2M)
EAT without TLB = 2M
```

A hit costs one TLB lookup plus one data memory access. A miss to a valid page costs a TLB lookup, page-table memory access, and data memory access. The simulator uses the hit ratio across all TLB searches, including misses that lead to a page fault. The no-TLB comparison assumes a page-table access plus a data access.

The model is analytical. It does not time Python operations or model caches, multi-level page tables, disk I/O, demand paging, page replacement, or operating-system scheduling.

## Sample workload

`data/sample_workload.json` describes a small sequence for explanation and reproducibility:

```json
{
  "address_space": 64,
  "page_size": 16,
  "addresses": [3, 19, 3, 35, 19, 3, 51]
}
```

With four frames, a TLB capacity of two, LRU replacement, `T = 10 ns`, and `M = 100 ns`, this sequence demonstrates hits, misses, and a page fault. The third VPN is invalid under the default mapping. The project report provides a step-by-step sample trace and calculated metrics.

## Run tests

From the project folder with the virtual environment active:

```powershell
python -m pytest
```

The tests cover address generation and validation, page and frame tables, address translation, TLB hit/miss and replacement behavior, performance formulas, full simulation runs, and visualization helpers. Pytest is included in `requirements.txt` for convenience.

## Dependencies

`requirements.txt` includes:

- **pandas** for tabular translation traces, page/frame tables, and metric summaries
- **matplotlib** and **pyqtgraph** for visualizations
- **PySide6** for the native desktop interface
- **plotly** for the additional standalone visualization module and its tests
- **pytest** for automated tests

Install the complete listed environment with `python -m pip install -r requirements.txt`.

## Documentation

- [`docs/architecture.md`](docs/architecture.md) describes the component flow.
- [`docs/algorithm.md`](docs/algorithm.md) outlines the translation algorithm.
- [`docs/project_report.md`](docs/project_report.md) contains the written project report.
- [`docs/viva_questions.md`](docs/viva_questions.md) contains review and viva preparation questions.
- [`PROJECT_REPORT.pdf`](PROJECT_REPORT.pdf) is the formatted report.
- [`assets/architecture.png`](assets/architecture.png) shows the system architecture.

## Troubleshooting

### PowerShell will not activate the virtual environment

Use the interpreter directly with `.\.venv\Scripts\python.exe`, or adjust the current PowerShell execution policy according to your machine's setup.

### The application fails while importing a visualization package

Activate the project virtual environment and install all dependencies from `requirements.txt`. Confirm that PySide6, PyQtGraph, Matplotlib, and pandas are installed in that same environment.

### A custom address is rejected

Check that addresses are integers in the configured range. For a 256-byte address space, valid addresses are 0 through 255. The address space must also be divisible by the selected page size.

### There is no TLB hit

A hit occurs only after the VPN has been inserted into the TLB by a previous valid translation and the entry has not been evicted. Repeatedly accessing an invalid VPN produces page faults because invalid pages are not cached as valid translations.

## License

No license file is currently included. Add a license before granting reuse or redistribution rights.
