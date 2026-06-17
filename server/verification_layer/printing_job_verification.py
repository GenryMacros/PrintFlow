from typing import List

from server.business_layer.printing_job_business import PrintingJobBusinessLayer
from server.db.db_client import DbClient
from server.models.printing_job import PrintingJobModel, PrintingJobPatchModel
from server.verification_layer.verification_layer import VerificationLayer, NoAccess


class PrintingJobVerificationLayer(VerificationLayer):
    def __init__(self, db_client: DbClient):
        super().__init__()
        self.printing_job_business = PrintingJobBusinessLayer(db_client)

    async def add_printing_job(self, access_token:str, job: PrintingJobModel) -> PrintingJobModel:
        decoded = await self.decode_token(access_token)

        job.issuer_phone = decoded.phone
        job.issuer_id = decoded.issuer_id
        return await self.printing_job_business.add_printing_job(job)

    async def printing_job_by_id(self, access_token:str, job_id: int) -> PrintingJobModel:
        decoded_token = await self.decode_token(access_token)
        self.verify_admin(decoded_token)

        printing_job = await self.printing_job_business.printing_job_by_id(decoded_token.issuer_id, job_id,
                                                             is_caller_admin=decoded_token.is_admin)
        return printing_job

    async def printing_jobs_by_issuer(self, access_token:str, start_timestamp: int, end_timestamp: int, issuer_id: int, status_filter = None, page: int = 1, page_size: int = 10) -> List[PrintingJobModel]:
        decoded_token = await self.decode_token(access_token)

        if decoded_token.issuer_id != issuer_id and not decoded_token.is_admin:
            raise NoAccess()
        return await self.printing_job_business.printing_jobs_by_issuer(start_timestamp, end_timestamp, issuer_id, status_filter, page, page_size)

    async def printing_jobs(self, access_token:str, start_timestamp: int, end_timestamp: int, status_filter = None, page: int = 1, page_size: int = 10) -> List[PrintingJobModel]:
        decoded_token = await self.decode_token(access_token)
        try:
            self.verify_admin(decoded_token)
        except NoAccess:
            return await self.printing_job_business.printing_jobs_by_issuer(start_timestamp, end_timestamp, decoded_token.issuer_id, status_filter, page, page_size)

        return await self.printing_job_business.printing_jobs(start_timestamp, end_timestamp, status_filter, page, page_size)

    async def delete_printing_job(self, access_token: str, job_id: int) -> PrintingJobModel:
        decoded_token = await self.decode_token(access_token)

        return await self.printing_job_business.delete_printing_job(decoded_token.issuer_id, job_id,
                                                              is_caller_admin=decoded_token.is_admin)

    async def printing_jobs_csv(self, access_token:str, start_timestamp: int, end_timestamp: int) -> List[List[str]]:
        decoded_token = await self.decode_token(access_token)
        self.verify_admin(decoded_token)

        return await self.printing_job_business.printing_jobs_csv(start_timestamp, end_timestamp)

    async def change_printing_job(self, access_token:str, request: PrintingJobPatchModel) -> PrintingJobModel:
        decoded_token = await self.decode_token(access_token)
        self.verify_admin(decoded_token)

        return await self.printing_job_business.change_printing_job(request)


if __name__ == '__main__':
    print(len("/Users/synkovskyi/Projects/PrinterMonitoring/downloads/08_06_2026/0633281399/кронштейн_на_окуляр (обрізаний) V3 (1).STEP"))