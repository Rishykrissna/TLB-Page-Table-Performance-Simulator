# Algorithm

1. Validate that the address space and page size are positive and divisible; validate each virtual address in `[0, address_space)`.
2. Decompose `VPN = VA // page_size` and `offset = VA % page_size`.
3. Search the TLB. On a hit, record a hit and compute `PA = frame * page_size + offset`.
4. On a TLB miss, consult the page table. An invalid entry produces a page fault; a valid entry inserts the VPN/frame pair in the TLB and computes the physical address.
5. For LRU, a successful lookup moves an entry to the most-recent end. For FIFO, lookup order does not change. When full, the oldest ordered entry is evicted.
6. Compute `H = hits / accesses`, then `EAT = H(T+M)+(1-H)(T+2M)`. Without a TLB, use `2M`.
