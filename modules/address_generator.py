"""Virtual-address generation and decomposition helpers."""

from __future__ import annotations

import random
from typing import Iterable

import pandas as pd


def validate_address_space(address_space: int, page_size: int) -> None:
    if address_space <= 0 or page_size <= 0:
        raise ValueError("Address space and page size must be positive.")
    if address_space % page_size != 0:
        raise ValueError("Address space must be divisible by page size.")


def validate_virtual_address(address: int, address_space: int) -> None:
    if not isinstance(address, int) or isinstance(address, bool):
        raise ValueError("Virtual addresses must be integers.")
    if address < 0 or address >= address_space:
        raise ValueError(f"Virtual address must be between 0 and {address_space - 1}.")


def decompose_address(address: int, page_size: int) -> tuple[int, int]:
    if page_size <= 0:
        raise ValueError("Page size must be positive.")
    return address // page_size, address % page_size


def generate_addresses(
    count: int, address_space: int, page_size: int, seed: int | None = None
) -> list[int]:
    validate_address_space(address_space, page_size)
    if count <= 0:
        raise ValueError("Number of addresses must be positive.")
    rng = random.Random(seed)
    return [rng.randrange(address_space) for _ in range(count)]


def parse_manual_addresses(text: str, address_space: int) -> list[int]:
    values: list[int] = []
    for raw in text.replace(",", " ").split():
        try:
            value = int(raw, 0)
        except ValueError as exc:
            raise ValueError(f"Invalid virtual address: {raw}") from exc
        validate_virtual_address(value, address_space)
        values.append(value)
    if not values:
        raise ValueError("Enter at least one virtual address.")
    return values


def addresses_dataframe(addresses: Iterable[int], page_size: int) -> pd.DataFrame:
    rows = []
    for access, address in enumerate(addresses, 1):
        vpn, offset = decompose_address(address, page_size)
        rows.append({"Access": access, "Virtual Address": address, "VPN": vpn, "Offset": offset})
    return pd.DataFrame(rows)
