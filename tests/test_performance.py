from modules.performance import calculate_performance


def test_performance_formula():
    metrics = calculate_performance(10, 8, 10, 100)
    assert metrics.misses == 2
    assert metrics.with_tlb_ns == 130.0
    assert metrics.without_tlb_ns == 200.0
    assert metrics.time_saved_ns == 70.0


def test_zero_memory_time_has_zero_percent_improvement():
    assert calculate_performance(1, 1, 0, 0).improvement_percent == 0
