from modules.address_translator import AddressTranslator
from modules.page_table import PageTable
from modules.tlb import TLB


def make_translator():
    return AddressTranslator(64, 16, PageTable(4, 4, {0: 2, 1: 3}), TLB(2))


def test_first_access_misses_then_repeated_access_hits():
    translator = make_translator()
    first, second = translator.run([3, 3])
    assert first.tlb_result == "Miss" and first.page_table_accessed
    assert second.tlb_result == "Hit" and not second.page_table_accessed
    assert second.physical_address == 35


def test_invalid_page_is_page_fault():
    result = make_translator().translate(32)
    assert result.tlb_result == "Miss" and result.status == "Page Fault" and result.physical_address is None
