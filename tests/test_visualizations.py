from modules.simulation import run_simulation
from modules.visualizations import (
    address_translation_flow,
    memory_mapping,
    performance_comparison,
    tlb_blocks,
    tlb_outcomes,
)


def test_visualizations_are_built_from_current_simulation_data():
    config = {
        "address_space": 64,
        "page_size": 16,
        "num_frames": 4,
        "tlb_capacity": 2,
        "policy": "LRU",
        "tlb_lookup_ns": 10,
        "memory_access_ns": 100,
        "num_addresses": 4,
    }
    result = run_simulation(config, [3, 19, 3, 35])
    selected = result.trace.iloc[0].to_dict()
    assert tlb_outcomes(result.performance).data[0].values == (1, 3)
    assert performance_comparison(result.performance).data[0].y == (200.0, result.performance.with_tlb_ns)
    assert len(address_translation_flow(selected).data) >= 7
    assert len(memory_mapping(result.page_table, result.frame_table).data) >= 2
    assert len(tlb_blocks(result.tlb, selected).data) == result.tlb.capacity
