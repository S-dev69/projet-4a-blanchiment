from dataclasses import dataclass


@dataclass(slots=True)
class Transaction:
    """Une transaction = une arête orientée src -> dst."""

    tx_id: str
    src: str
    dst: str
    amount: float
    step: int = 0
    tx_type: str = "TRANSFER"
    is_fraud: bool = False
