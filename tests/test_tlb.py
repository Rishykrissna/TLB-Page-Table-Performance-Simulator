from modules.tlb import TLB


def test_lru_replaces_least_recently_used():
    tlb = TLB(2, "LRU")
    tlb.insert(1, 10); tlb.insert(2, 20); assert tlb.lookup(1) == 10; tlb.insert(3, 30)
    assert [e.vpn for e in tlb.entries()] == [1, 3]


def test_fifo_replaces_oldest_even_after_lookup():
    tlb = TLB(2, "FIFO")
    tlb.insert(1, 10); tlb.insert(2, 20); assert tlb.lookup(1) == 10; tlb.insert(3, 30)
    assert [e.vpn for e in tlb.entries()] == [2, 3]
