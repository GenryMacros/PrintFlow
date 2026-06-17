from typing import List, Optional

from server.db.tables.color import Color
from server.db.tables.plastic import Plastic
from server.db.tables.plastic_type import PlasticType
from server.db.tables.print_user import PrintUser
from server.db.tables.printing_job import PrintJob
from server.db.tables.project import Project
from server.db.tables.status import Status
from server.db.tables.vendor import Vendor
from server.models.printing_job import PrintingJobPatchModel


class DbClient:

    async def select_users(self) -> List[PrintUser]:
        pass

    async def add_user(self, user: PrintUser) -> PrintUser:
        pass

    async def select_colors(self) -> List[Color]:
        pass

    async def select_color_by_rgb(
            self,
            r: int,
            g: int,
            b: int,
            acceptable_range=10
    ) -> Optional[Color]:
        pass

    async def add_color(self, color: Color) -> Color:
        pass

    async def select_color_by_id(self, color_id: int) -> Optional[Color]:
        pass

    async def update_color(self, updated: Color) -> Color:
        pass

    async def delete_color(self, color: Color) -> Color:
        pass

    async def select_projects(self) -> List[Project]:
        pass

    async def select_projects_by_name(self, name: str) -> Optional[Project]:
        pass

    async def add_project(self, project: Project) -> Project:
        pass

    async def delete_project(self, project: Project) -> Project:
        pass

    async def select_plastic_types(self) -> List[PlasticType]:
        pass

    async def add_plastic_type(self, plastic_type: PlasticType) -> PlasticType:
        pass

    async def select_plastic_type_by_name(self, plastic_type_name: str) -> PlasticType:
        pass

    async def select_vendors(self) -> List[Vendor]:
        pass

    async def select_vendor_by_name(self, name: str) -> Vendor:
        pass

    async def select_vendor_by_id(self, color_id: int) -> Optional[Vendor]:
        pass

    async def add_vendor(self, vendor: Vendor) -> Vendor:
        pass

    async def select_statuses(self) -> List[Status]:
        pass

    async def select_status_by_name(self, name: str) -> Optional[Status]:
        pass

    async def select_status_by_id(self, status_id: int) -> Optional[Status]:
        pass

    async def select_plastic(self) -> List[Plastic]:
        pass

    async def select_plastic_type_by_id(self, plastic_type_id: int) -> Optional[PlasticType]:
        pass

    async def select_plastic_by_color(self, color: Color) -> List[Plastic]:
        pass

    async def select_plastic_by_type(self, plastic_type: PlasticType) -> List[Plastic]:
        pass

    async def select_plastic_by_color_type(self, plastic_type: int, color_id: int) -> List[Plastic]:
        pass

    async def select_plastic_by_id(self, plastic_id: int) -> Optional[Plastic]:
        pass

    async def add_plastic(self, plastic: Plastic) -> Plastic:
        pass

    async def update_plastic(self, updated: Plastic) -> Plastic:
        pass

    async def delete_plastic(self, plastic_id: int) -> Plastic:
        pass

    async def select_printing_jobs_by_issuer(self, start_timestamp: int, end_timestamp: int, issuer_id: int, status_filter=None, page: int = 1, page_size: int = 10) -> List[PrintJob]:
        pass

    async def select_printing_job_by_id(self, job_id: int) -> Optional[PrintJob]:
        pass

    async def select_project_by_id(self, project_id: int) -> Optional[Project]:
        pass

    async def select_printing_jobs(self, start_timestamp: int, end_timestamp: int, status_filter=None, page: int = 1, page_size: int = 10) -> List[PrintJob]:
        pass

    async def add_printing_job(self, printing_job: PrintJob) -> PrintJob:
        pass

    async def delete_printing_job(self, job_id: int) -> PrintJob:
        pass

    async def select_user_by_phone(self, phone: str) -> Optional[PrintUser]:
        pass

    async def select_user_by_id(self, user_id: int) -> Optional[PrintUser]:
        pass

    async def update_printing_job(self, request: PrintingJobPatchModel) -> PrintJob:
        pass

    async def select_all_printing_jobs(self, start_timestamp: int, end_timestamp: int) -> List[PrintJob]:
        pass
