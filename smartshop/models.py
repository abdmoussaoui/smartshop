from dataclasses import dataclass


@dataclass(frozen=True)
class Totals:
    subtotal: int
    discount: int
    total: int
