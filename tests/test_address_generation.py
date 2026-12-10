import pytest

from modules.address_generator import decompose_address, generate_addresses, parse_manual_addresses


def test_generation_is_reproducible_and_decomposition_is_correct():
    assert generate_addresses(3, 64, 16, seed=7) == generate_addresses(3, 64, 16, seed=7)
    assert decompose_address(35, 16) == (2, 3)


def test_address_validation():
    with pytest.raises(ValueError):
        parse_manual_addresses("64", 64)
