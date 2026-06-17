from typing import List

from pydantic import BaseModel


class PlasticModel(BaseModel):
    color: List[int] | str
    vendor: str
    type: str
    kg_left: float
    id: int = -1
