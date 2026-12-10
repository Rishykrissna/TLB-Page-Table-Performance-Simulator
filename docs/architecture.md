# System Architecture

```text
Virtual Address Generator → Address Decomposition → TLB Lookup
                                      ↓                  ↓
                              VPN + offset       Hit → physical address
                                                       ↓
                              Miss → Page Table Lookup → valid mapping → TLB update
                                      ↓
                                  invalid → Page Fault
                                                       ↓
                                      Performance Analyzer
```

The image version is stored at `assets/architecture.png`.
