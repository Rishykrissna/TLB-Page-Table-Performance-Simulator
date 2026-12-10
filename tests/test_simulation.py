from modules.frame_table import FrameTable
from modules.page_table import PageTable
from modules.simulation import build_default_mapping, run_simulation


def test_default_mapping_never_reuses_a_physical_frame():
    mapping = build_default_mapping(num_virtual_pages=10, num_frames=3)
    assert len(mapping) == 3
    assert len(set(mapping.values())) == len(mapping)
    assert set(mapping.values()) == {0, 1, 2}


def test_excess_virtual_pages_remain_invalid_and_frame_table_stays_synced():
    config = {
        "address_space": 160,
        "page_size": 16,
        "num_frames": 2,
        "tlb_capacity": 2,
        "policy": "LRU",
        "tlb_lookup_ns": 10,
        "memory_access_ns": 100,
        "num_addresses": 1,
        "seed": 1,
    }
    result = run_simulation(config, [48])
    assert result.page_table.lookup(0).valid
    assert result.page_table.lookup(1).valid
    assert not result.page_table.lookup(3).valid
    frame_rows = result.frame_table.to_dataframe()
    assert frame_rows["Status"].tolist() == ["Occupied", "Occupied"]
    assert result.trace.iloc[0]["status"] == "Page Fault"


def test_frame_table_detects_an_invalid_duplicate_page_table_state():
    table = PageTable(3, 2)
    table._entries[0] = table._entries[0].__class__(0, 0, True)
    table._entries[1] = table._entries[1].__class__(1, 0, True)
    try:
        FrameTable(2).sync_from_page_table(table)
    except ValueError as exc:
        assert "multiple virtual pages" in str(exc)
    else:
        raise AssertionError("Expected duplicate frame detection")
