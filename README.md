# TLB and Page Table Performance Simulator

An interactive PySide6 desktop application for demonstrating virtual-address decomposition, page-table lookup, TLB hit/miss behavior, LRU/FIFO replacement, page faults, and analytical effective access time.

## Run

```powershell
.\.venv313\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

The application opens as a native Windows desktop window. Run tests with the configured Python environment.

## Architecture

Core logic is in `modules/`; the UI is in `app.py`. The simulator uses `VPN = VA // page_size`, `offset = VA % page_size`, and `PA = frame * page_size + offset`. Default mappings intentionally leave every third virtual page invalid so page-fault handling is visible.

## Performance model

For TLB lookup time `T`, memory access time `M`, and measured hit ratio `H`, the simulator uses `EAT = H(T + M) + (1-H)(T + 2M)`. Without a TLB it uses two memory accesses: page-table access plus data access (`2M`). These are analytical nanoseconds, not Python wall-clock timings.

## Deliverables

- `docs/architecture.md`, `docs/algorithm.md`, `docs/project_report.md`, `docs/viva_questions.md`
- `assets/architecture.png`
- reproducible pytest tests under `tests/`
