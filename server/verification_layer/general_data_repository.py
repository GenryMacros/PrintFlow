from typing import List

from server.business_layer.general_business import GeneralBusinessLayer
from server.db.db_client import DbClient
from server.models.project import ProjectModel
from server.models.status import StatusModel
from server.verification_layer.verification_layer import VerificationLayer


class GeneralVerification(VerificationLayer):
    def __init__(self, db_client: DbClient):
        super().__init__()
        self.general_business = GeneralBusinessLayer(db_client)

    async def select_statuses(self, access_token: str) -> List[StatusModel]:
        await self.decode_token(access_token)

        return await self.general_business.select_statuses()

    async def select_projects(self, access_token: str) -> List[ProjectModel]:
        await self.decode_token(access_token)

        return await self.general_business.select_projects()

    async def delete_project(self, access_token: str, project_name: str) -> ProjectModel:
        decoded_token = await self.decode_token(access_token)
        self.verify_admin(decoded_token)

        return await self.general_business.delete_project(project_name)

    async def add_project(self, access_token: str, project_name: str) -> ProjectModel:
        decoded_token = await self.decode_token(access_token)
        self.verify_admin(decoded_token)

        return await self.general_business.add_project(project_name)