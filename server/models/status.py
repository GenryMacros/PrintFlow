from typing import List

from pydantic import BaseModel


class StatusModel(BaseModel):
    name: str


class StatusListModel(BaseModel):
    data: List[StatusModel]
