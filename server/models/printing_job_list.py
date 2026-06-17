from typing import List

from pydantic import BaseModel

from server.models.printing_job import PrintingJobModel


class PrintingJobList(BaseModel):
    data: List[PrintingJobModel]
