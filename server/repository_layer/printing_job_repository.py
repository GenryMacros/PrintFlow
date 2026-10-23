from datetime import datetime
from pathlib import Path
from typing import List

from server.db.db_client import DbClient
from server.db.tables.printing_job import PrintJob
from server.models.palstic import PlasticModel
from server.models.printing_job import PrintingJobModel, PrintingJobPatchModel


class PrintingJobRepository:
    def __init__(self, db_client: DbClient):
        self.db_client = db_client

    async def add_printing_job(self, job: PrintingJobModel) -> PrintingJobModel:
        plastic = await self.db_client.select_plastic_by_id(job.plastic.id)
        if not plastic:
            if type(job.plastic.color) == str:
                job.plastic.color = self.__hex2rgb(job.plastic.color)
            color = await self.db_client.select_color_by_rgb(job.plastic.color[0],
                                                       job.plastic.color[1],
                                                       job.plastic.color[2],
                                                       10)
            plastic_type = await self.db_client.select_plastic_type_by_name(job.plastic.type)
            plastic = await self.db_client.select_plastic_by_color_type(plastic_type.id, color.id)
            if not plastic:
                raise NotImplementedError("Plastic not found")

        issuer = await self.db_client.select_user_by_phone(job.issuer_phone)

        if not issuer:
            raise NotImplementedError("Issuer not found")

        project = await self.db_client.select_projects_by_name(job.project_name)

        if not project:
            raise NotImplementedError("Project not found")

        status = await self.db_client.select_status_by_name(job.status_name)

        if not status:
            raise NotImplementedError("Status not found")

        job2insert = PrintJob(id=-1,
                              model_file_path=job.model_file_name,
                              density=job.density,
                              project_id=project.id,
                              creation_date=job.creation_date,
                              estimated_end_date=job.estimated_end_date,
                              plastic_id=plastic[0].id,
                              description=job.description,
                              issuer_id=issuer.id,
                              status_id=status.id,
                              required_amount=job.required_amount,
                              ready_amount=job.ready_amount,
                              used_plastic=job.used_plastic)
        result = await self.db_client.add_printing_job(job2insert)
        job.id = result.id
        return job

    async def printing_job_by_id(self, job_id: int) -> PrintingJobModel | None:
        job = await self.db_client.select_printing_job_by_id(job_id)
        output = await self.__printing_tables2models([job])
        if not output:
            return None
        return output[0]

    async def printing_jobs_by_issuer(self,  start_timestamp: int, end_timestamp: int, issuer_id: int, status_filter=None, page: int = 1, page_size: int = 10) -> List[PrintingJobModel]:
        if status_filter:
            status = await self.db_client.select_status_by_name(status_filter)

            if not status:
                raise NotImplementedError("Status not found")

            status_filter = status.id

        db_result = await self.db_client.select_printing_jobs_by_issuer(start_timestamp, end_timestamp, issuer_id, status_filter, page, page_size)
        return await self.__printing_tables2models(db_result)

    async def printing_jobs(self, start_timestamp: int, end_timestamp: int, status_filter=None, page: int = 1, page_size: int = 10) -> List[PrintingJobModel]:
        if status_filter:
            status = await self.db_client.select_status_by_name(status_filter)

            if not status:
                raise NotImplementedError("Status not found")

            status_filter = status.id
        db_result = await self.db_client.select_printing_jobs(start_timestamp, end_timestamp, status_filter, page, page_size)
        return await self.__printing_tables2models(db_result)

    async def printing_jobs_csv(self, start_timestamp: int, end_timestamp: int) -> List[List[str]]:
        db_result = await self.db_client.select_all_printing_jobs(start_timestamp, end_timestamp)
        converted = await self.__printing_tables2models(db_result)
        data = [
            ["Файл", "Проєкт", "Дедлайн", "Статус", "Телефон замовника","Ім'я замовника", "Замовлена кількість", "Надрукована кількість", "Тип пластику", "Використано~"],
        ]
        for job in converted:
            if job.project_name.lower() == "інше":
                continue
            data.append([
                job.model_file_name,
                job.project_name,
                datetime.fromtimestamp(job.estimated_end_date).strftime("%Y-%m-%d"),
                job.status_name,
                job.issuer_phone,
                job.issuer_name,
                str(job.required_amount),
                str(job.ready_amount),
                job.plastic.type,
                str(int(job.used_plastic * job.required_amount))
            ])
        return data

    async def delete_printing_job(self, job_id: int) -> PrintingJobModel:
        printing_job = await self.db_client.delete_printing_job(job_id)
        res = await self.__printing_tables2models([printing_job])
        return res[0]

    async def change_printing_job(self, request: PrintingJobPatchModel) -> PrintingJobModel:
        status = None
        if request.status_name:
            status = await self.db_client.select_status_by_name(request.status_name)

        if not status:
            request.status_name = None
        else:
            request.status_name = status.id


        printing_job = await self.db_client.update_printing_job(request)
        output = await self.__printing_tables2models([printing_job])
        return output[0]

    async def __printing_tables2models(self, tables: List[PrintJob]) -> List[PrintingJobModel]:
        output = []
        for job in tables:
            plastic_db = await self.db_client.select_plastic_by_id(job.plastic_id)
            color = await self.db_client.select_color_by_id(plastic_db.color_id)
            vendor = await self.db_client.select_vendor_by_id(plastic_db.vendor_id)
            plastic_type = await self.db_client.select_plastic_type_by_id(plastic_db.plastic_type_id)
            plastic = PlasticModel(
                id=plastic_db.id,
                color=[color.r, color.g, color.b],
                vendor=vendor.name,
                type=plastic_type.name,
                kg_left=plastic_db.kg_left
            )
            project = await self.db_client.select_project_by_id(job.project_id)
            issuer = await self.db_client.select_user_by_id(job.issuer_id)
            status = await self.db_client.select_status_by_id(job.status_id)
            job_model = PrintingJobModel(id=job.id,
                                         density=job.density,
                                         plastic=plastic,
                                         model_file_name=Path(job.model_file_path).name,
                                         project_name=project.name,
                                         creation_date=job.creation_date,
                                         estimated_end_date=job.estimated_end_date,
                                         description=job.description,
                                         issuer_phone=issuer.phone,
                                         required_amount=job.required_amount,
                                         ready_amount=job.ready_amount,
                                         status_name=status.name,
                                         used_plastic=job.used_plastic,
                                         issuer_name=issuer.name)
            output.append(job_model)
        return output

    def __hex2rgb(self, hex_color: str) -> List[int]:
        try:
            cleaned_hex = hex_color.lstrip('#')

            # 2. Slice into pairs of 2 and convert each pair from base-16 hex to decimal
            rgb_list = [int(cleaned_hex[i:i + 2], 16) for i in (0, 2, 4)]

            return rgb_list
        except ValueError as e:
            return eval(hex_color)
