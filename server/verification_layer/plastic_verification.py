from typing import List

from server.db.db_client import DbClient
from server.models.color import ColorModel
from server.models.palstic import PlasticModel
from server.models.plastic_type import PlasticTypeModel
from server.models.vendor import VendorModel
from server.repository_layer.plastic_repository import PlasticRepository
from server.verification_layer.verification_layer import VerificationLayer


class PlasticVerification(VerificationLayer):
    def __init__(self, db_client: DbClient):
        super().__init__()
        self.plastic_business = PlasticRepository(db_client)

    async def add_new_plastic(self, access_token: str, new_plastic: PlasticModel) -> PlasticModel:
        decoded_token = await self.decode_token(access_token)
        self.verify_admin(decoded_token)

        return await self.plastic_business.add_new_plastic(new_plastic)

    async def remove_plastic(self, access_token: str, plastic_id: int) -> PlasticModel:
        decoded_token = await self.decode_token(access_token)
        self.verify_admin(decoded_token)

        return await self.plastic_business.remove_plastic(plastic_id)

    async def update_plastic_amount(self, access_token: str, new_plastic: PlasticModel) -> PlasticModel:
        decoded_token = await self.decode_token(access_token)
        self.verify_admin(decoded_token)

        return await self.plastic_business.update_plastic_amount(new_plastic)

    async def plastic(self, access_token: str) -> List[PlasticModel]:
        await self.decode_token(access_token)
        return await self.plastic_business.plastic()

    async def vendors(self, access_token: str) -> List[VendorModel]:
        await self.decode_token(access_token)
        return await self.plastic_business.vendors()

    async def plastic_types(self, access_token: str) -> List[PlasticTypeModel]:
        await self.decode_token(access_token)
        return await self.plastic_business.plastic_types()

    async def plastic_colors(self, access_token: str) -> List[ColorModel]:
        await self.decode_token(access_token)
        return await self.plastic_business.plastic_colors()
