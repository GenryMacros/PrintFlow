from typing import List

from server.db.db_client import DbClient
from server.models.color import ColorModel
from server.models.palstic import PlasticModel
from server.models.plastic_type import PlasticTypeModel
from server.models.vendor import VendorModel
from server.repository_layer.plastic_repository import PlasticRepository


class PlasticBusinessLayer:
    def __init__(self, db_client: DbClient):
        self.plastic_repo = PlasticRepository(db_client)

    async def add_new_plastic(self, new_plastic: PlasticModel) -> PlasticModel:

        return await self.plastic_repo.add_new_plastic(new_plastic)

    async def remove_plastic(self, plastic_id: int) -> PlasticModel:

        return await self.plastic_repo.remove_plastic(plastic_id)

    async def update_plastic_amount(self, new_plastic: PlasticModel) -> PlasticModel:

        return await self.plastic_repo.update_plastic_amount(new_plastic)

    async def plastic(self) -> List[PlasticModel]:

        return await self.plastic_repo.plastic()

    async def vendors(self) -> List[VendorModel]:
        return await self.plastic_repo.vendors()

    async def plastic_types(self) -> List[PlasticTypeModel]:
        return await self.plastic_repo.plastic_types()

    async def plastic_colors(self) -> List[ColorModel]:
        return await self.plastic_repo.plastic_colors()
