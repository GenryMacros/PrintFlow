from typing import List

from server.db.db_client import DbClient
from server.models.project import ProjectModel
from server.models.status import StatusModel
from server.repository_layer.general_data_repository import GeneralDataRepository


class GeneralBusinessLayer:
    def __init__(self, db_client: DbClient):
        self.plastic_repo = GeneralDataRepository(db_client)

    async def select_statuses(self) -> List[StatusModel]:
        return await self.plastic_repo.select_statuses()

    async def select_projects(self) -> List[ProjectModel]:
        return await self.plastic_repo.select_projects()

    async def delete_project(self, project_name: str) -> ProjectModel:
        return await self.plastic_repo.delete_project(project_name)

    async def add_project(self, project_name: str) -> ProjectModel:
        return await self.plastic_repo.add_project(project_name)
