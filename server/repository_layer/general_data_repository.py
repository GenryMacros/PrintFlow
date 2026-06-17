from typing import List

from server.db.db_client import DbClient
from server.db.tables.project import Project
from server.models.project import ProjectModel
from server.models.status import StatusModel


class GeneralDataRepository:
    def __init__(self, db_client: DbClient):
        self.db_client = db_client

    async def select_statuses(self) -> List[StatusModel]:
        db_result = await self.db_client.select_statuses()
        output = []
        for status in db_result:
            output.append(StatusModel(name=status.name))
        return output

    async def select_projects(self) -> List[ProjectModel]:
        db_result = await self.db_client.select_projects()
        output = []
        for project in db_result:
            output.append(ProjectModel(name=project.name))
        return output

    async def delete_project(self, project_name: str) -> ProjectModel:
        project_in_db = await self.db_client.select_projects_by_name(project_name)
        if not project_in_db:
            raise Exception(f"Project {project_name} not found")

        await self.db_client.delete_project(project_in_db)
        return ProjectModel(name=project_name)

    async def add_project(self, project_name: str) -> ProjectModel:
        new_project = Project(-1, project_name)
        await self.db_client.add_project(new_project)
        return ProjectModel(name=project_name)
