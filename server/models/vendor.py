from typing import List

from pydantic import BaseModel


class VendorModel(BaseModel):
    name: str

class VendorListModel(BaseModel):
    data: List[VendorModel]
