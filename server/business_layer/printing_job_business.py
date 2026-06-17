import os

from typing import List
from datetime import datetime

from server.business_layer.telegram.telegram_message_sender import TelegramMessageSender
from server.business_layer.trimesh.plastic_usage_estimator import PlasticUsageEstimator
from server.data_streamer.data_streamer import DataStreamer
from server.db.db_client import DbClient
from server.models.printing_job import PrintingJobModel, PrintingJobPatchModel
from server.repository_layer.printing_job_repository import PrintingJobRepository
from server.verification_layer.verification_layer import NoAccess


class PrintingJobBusinessLayer:
    def __init__(self, db_client: DbClient):
        self.telegram_message_sender = TelegramMessageSender.get_instance()
        self.db_client = db_client
        self.plastic_usage_estimator = PlasticUsageEstimator.get_instance()
        self.printing_job_repo = PrintingJobRepository(db_client)
        self.file_save_path = os.environ.get("FILE_SAVE_PATH")

    async def add_printing_job(self, job: PrintingJobModel) -> PrintingJobModel:
        if not job.file:
            raise FileNotFoundError("No file provided")
        else:
            file_path = os.path.join(self.file_save_path, self.__current_date_str(), job.issuer_phone, job.model_file_name)
            os.makedirs(os.path.dirname(file_path), exist_ok=True)

            with open(file_path, "wb") as buffer:
                buffer.write(job.file)
            job.model_file_name = file_path

        plastic_usage_estimation = self.plastic_usage_estimator.estimate_plastic_grams(file_path)
        job.used_plastic = plastic_usage_estimation

        new_job = await self.printing_job_repo.add_printing_job(job)

        self.__set_printing_job_real_used_plastic(new_job)
        telegram_message = f"Новий запит на друк від ...{new_job.issuer_phone[6:]}! "
        self.telegram_message_sender.send_message(telegram_message)
        return new_job

    async def printing_job_by_id(self, caller_id: int, job_id: int, is_caller_admin: bool) -> PrintingJobModel:
        printing_job = await self.printing_job_repo.printing_job_by_id(job_id)
        if printing_job.issuer_id != caller_id and not is_caller_admin:
            raise NoAccess()
        self.__set_printing_job_real_used_plastic(printing_job)
        return printing_job

    async def printing_jobs_by_issuer(self, start_timestamp: int, end_timestamp: int, issuer_id: int,  status_filter = None, page: int = 1, page_size: int = 10) -> List[PrintingJobModel]:
        printing_jobs = await self.printing_job_repo.printing_jobs_by_issuer(start_timestamp,
                                                              end_timestamp,
                                                              issuer_id,
                                                              status_filter = status_filter,
                                                              page = page,
                                                              page_size=page_size)
        for job in printing_jobs:
            self.__set_printing_job_real_used_plastic(job)
        return printing_jobs

    async def printing_jobs(self, start_timestamp: int, end_timestamp: int,status_filter=None, page: int = 1, page_size: int = 10) -> List[PrintingJobModel]:
        printing_jobs = await self.printing_job_repo.printing_jobs(start_timestamp,
                                                    end_timestamp,
                                                    status_filter,
                                                    page=page,
                                                    page_size=page_size)
        for job in printing_jobs:
            self.__set_printing_job_real_used_plastic(job)
        return printing_jobs

    async def printing_jobs_csv(self, start_timestamp: int, end_timestamp: int) -> List[List[str]]:
        printing_jobs = await self.printing_job_repo.printing_jobs_csv(start_timestamp, end_timestamp)
        return printing_jobs

    async def delete_printing_job(self, caller_id: int, job_id: int, is_caller_admin: bool) -> PrintingJobModel:
        printing_job = await self.printing_job_repo.printing_job_by_id(job_id)
        if printing_job.issuer_id != caller_id and not is_caller_admin:
            raise NoAccess()
        return await self.printing_job_repo.delete_printing_job(job_id)

    async def change_printing_job(self, request: PrintingJobPatchModel) -> PrintingJobModel:
        output = await self.printing_job_repo.change_printing_job(request)

        if request.status_name:
            await DataStreamer.get_isntance().notify_job_owner(output.id, output.status_name, output.issuer_phone)

        return output

    def __set_printing_job_real_used_plastic(self, job: PrintingJobModel) -> PrintingJobModel:
        job.used_plastic = job.used_plastic * job.required_amount
        return job

    def __current_date_str(self) -> str:
        return datetime.now().strftime("%d_%m_%Y")