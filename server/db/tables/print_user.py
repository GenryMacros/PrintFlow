from dataclasses import dataclass


@dataclass
class PrintUser:
    id: int
    name: str
    phone: str
    is_admin: bool = False