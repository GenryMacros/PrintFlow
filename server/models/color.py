from typing import List

from pydantic import BaseModel


class ColorModel(BaseModel):
    value: str | List[int]


class ColorListModel(BaseModel):
    data: List[ColorModel]