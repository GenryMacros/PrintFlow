from dataclasses import dataclass


@dataclass
class Plastic:
    id: int
    color_id: int
    plastic_type_id: int
    vendor_id: int
    kg_left: float
