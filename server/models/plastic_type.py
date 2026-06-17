from typing import List

from pydantic import BaseModel


class PlasticTypeModel(BaseModel):
    name: str


class PlasticTypeListModel(BaseModel):
    data: List[PlasticTypeModel]
