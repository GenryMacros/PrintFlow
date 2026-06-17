from typing import List
from pydantic import BaseModel
from server.models.palstic import PlasticModel


class PlasticListModel(BaseModel):
    data: List[PlasticModel]
