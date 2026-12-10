import pytest

from modules.page_table import PageTable


def test_mapping_and_invalid_entry():
    table = PageTable(4, 2, {0: 1})
    assert table.lookup(0).valid and table.lookup(0).physical_frame == 1
    assert not table.lookup(1).valid


def test_frame_cannot_be_double_mapped():
    table = PageTable(4, 2, {0: 1})
    with pytest.raises(ValueError):
        table.map_page(1, 1)


def test_constructor_rejects_duplicate_frame_assignments():
    with pytest.raises(ValueError, match="already mapped"):
        PageTable(4, 2, {0: 1, 1: 1})
