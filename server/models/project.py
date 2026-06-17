from typing import List

from pydantic import BaseModel


class ProjectModel(BaseModel):
    name: str


class ProjectListModel(BaseModel):
    data: List[ProjectModel]
