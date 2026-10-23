from typing import List

from pydantic import BaseModel

from server.models.palstic import PlasticModel


class PrintingJobModel(BaseModel):
    density: int
    plastic: PlasticModel
    model_file_name: str
    project_name: str
    creation_date: int
    estimated_end_date: int
    description: str
    issuer_phone: str
    status_name: str
    file: bytes = None
    id: int = -1
    issuer_id: int = -1
    required_amount: int = 1
    ready_amount: int = 0
    used_plastic: float = 0
    issuer_name: str = None


class PrintingJobPatchModel(BaseModel):
    estimated_end_date: int
    required_amount: int = 1
    ready_amount: int = 0
    status_name: str = None
    id: int = -1
    used_plastic: float = 0


class PrintingJobGetModel(BaseModel):
    issuer: str
    start: int
    end: int
    id: int = -1
    status_filter: str = None
    page: int = 1
    page_size: int = 10


class PrintingCsvModel(BaseModel):
    csv_data: List[List[str]]

