from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import List, Optional

import psycopg2
from psycopg2.extras import RealDictCursor

from server.db.db_client import DbClient
from server.db.tables.color import Color
from server.db.tables.plastic import Plastic
from server.db.tables.plastic_type import PlasticType
from server.db.tables.print_user import PrintUser
from server.db.tables.printing_job import PrintJob
from server.db.tables.project import Project
from server.db.tables.status import Status
from server.db.tables.vendor import Vendor
from server.models.printing_job import PrintingJobModel, PrintingJobPatchModel
from server.verification_layer.verification_layer import NoAccess

ROOT_DIR = Path(__file__).parent


class PostgresDbClient(DbClient):
    INSTANCE = None

    def __init__(self):
        self.max_page_size = 30
        config_path = os.path.join(ROOT_DIR, "connection_config.json")
        if os.path.exists(config_path):
            with open(config_path, "r") as f:
                config_data = json.load(f)
                self.connection = psycopg2.connect(
                    host=config_data["host"],
                    port=config_data["port"],
                    database=config_data["dbname"],
                    user=config_data["user"],
                    password=config_data["password"]
                )
        else:
            raise Exception(f"Config file not found at {config_path}")
        self.connection.autocommit = True

    @classmethod
    def get_instance(cls) -> PostgresDbClient:
        if not cls.INSTANCE:
            cls.INSTANCE = PostgresDbClient()
        return cls.INSTANCE

    async def _execute(
        self,
        query: str,
        params: tuple = (),
        fetchone: bool = False,
        fetchall: bool = False
    ):
        with self.connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(query, params)

            if fetchone:
                return cursor.fetchone()

            if fetchall:
                return cursor.fetchall()

    async def select_users(self) -> List[PrintUser]:
        rows = await self._execute(
            "SELECT * FROM print_user",
            fetchall=True
        )

        return [PrintUser(**row) for row in rows]

    async def select_user_by_phone(self, phone: str) -> Optional[PrintUser]:
        row = await self._execute(
            """
            SELECT *
            FROM print_user
            WHERE phone = %s
            """,
            (phone,),
            fetchone=True
        )

        return PrintUser(**row) if row else None

    async def select_user_by_id(self, user_id: int) -> Optional[PrintUser]:
        row = await self._execute(
            """
            SELECT *
            FROM print_user
            WHERE id = %s
            """,
            (user_id,),
            fetchone=True
        )

        return PrintUser(**row) if row else None

    async def add_user(self, user: PrintUser) -> PrintUser:
        row = await self._execute(
            """
            INSERT INTO print_user(name, phone, is_admin)
            VALUES (%s, %s, %s)
            RETURNING *
            """,
            (
                user.name,
                user.phone,
                user.is_admin
            ),
            fetchone=True
        )

        return PrintUser(**row)

    async def select_colors(self) -> List[Color]:
        rows = await self._execute(
            "SELECT * FROM color",
            fetchall=True
        )

        return [Color(**row) for row in rows]

    async def select_color_by_id(self, color_id: int) -> Optional[Color]:
        row = await self._execute(
            """
            SELECT *
            FROM color
            WHERE id = %s
            LIMIT 1
            """,
            (color_id,),
            fetchone=True
        )

        return Color(**row) if row else None

    async def select_color_by_rgb(
            self,
            r: int,
            g: int,
            b: int,
            acceptable_range=10
    ) -> Optional[Color]:

        row = await self._execute(
            """
            SELECT *
            FROM color
            WHERE
                r BETWEEN %s AND %s
                AND g BETWEEN %s AND %s
                AND b BETWEEN %s AND %s
            LIMIT 1
            """,
            (
                r - acceptable_range,
                r + acceptable_range,
                g - acceptable_range,
                g + acceptable_range,
                b - acceptable_range,
                b + acceptable_range
            ),
            fetchone=True
        )

        return Color(**row) if row else None

    async def add_color(self, color: Color) -> Color:
        row = await self._execute(
            """
            INSERT INTO color(r, g, b)
            VALUES (%s, %s, %s)
            RETURNING *
            """,
            (
                color.r,
                color.g,
                color.b
            ),
            fetchone=True
        )

        return Color(**row)

    async def update_color(self, updated: Color) -> Color:
        row = await self._execute(
            """
            UPDATE color
            SET
                r = %s,
                g = %s,
                b = %s
            WHERE id = %s
            RETURNING *
            """,
            (
                updated.r,
                updated.g,
                updated.b,
                updated.id
            ),
            fetchone=True
        )
        # UPDATE printing_job SET plastic_id=1 WHERE id in (17,18,19,20,21,22,23,24,25,36,47);
        return Color(**row)

    async def delete_color(self, color: Color) -> Color:
        row = await self._execute(
            """
            DELETE FROM color
            WHERE id = %s
            RETURNING *
            """,
            (color.id,),
            fetchone=True
        )

        return Color(**row)

    async def select_projects(self) -> List[Project]:
        rows = await self._execute(
            "SELECT * FROM project",
            fetchall=True
        )

        return [Project(**row) for row in rows]

    async def select_projects_by_name(self, name: str) -> Optional[Project]:
        row = await self._execute(
            """
            SELECT * FROM project
            WHERE name = %s
            LIMIT 1
            """,
            (name,),
            fetchall=True
        )
        row = row[0]

        return Project(**row) if row else None

    async def select_project_by_id(self, project_id: int) -> Optional[Project]:
        row = await self._execute(
            """
            SELECT * FROM project
            WHERE id = %s
            LIMIT 1
            """,
            (project_id,),
            fetchall=True
        )
        row = row[0]
        return Project(**row) if row else None

    async def add_project(self, project: Project) -> Project:
        row = await self._execute(
            """
            INSERT INTO project(name)
            VALUES (%s)
            RETURNING *
            """,
            (project.name,),
            fetchone=True
        )

        return Project(**row)

    async def delete_project(self, project: Project) -> Project:
        row = await self._execute(
            """
            DELETE FROM project
            WHERE id = %s
            """,
            (project.id,),
            fetchone=True
        )

        return Project(**row)

    async def select_plastic_types(self) -> List[PlasticType]:
        rows = await self._execute(
            "SELECT * FROM plastic_type",
            fetchall=True
        )

        return [PlasticType(**row) for row in rows]

    async def select_plastic_type_by_id(self, plastic_type_id: int) -> Optional[PlasticType]:
        row = await self._execute(
            """
            SELECT *
            FROM plastic_type
            WHERE id = %s
            LIMIT 1
            """,
            (plastic_type_id,),
            fetchone=True
        )

        return PlasticType(**row) if row else None

    async def add_plastic_type(self, plastic_type: PlasticType) -> PlasticType:
        row = await self._execute(
            """
            INSERT INTO plastic_type(name)
            VALUES (%s)
            RETURNING *
            """,
            (plastic_type.name,),
            fetchone=True
        )

        return PlasticType(**row)

    async def select_plastic_type_by_name(self, plastic_type_name: str) -> PlasticType:
        row = await self._execute(
            """
            SELECT *
            FROM plastic_type
            WHERE name = %s
            """,
            (plastic_type_name,),
            fetchone=True
        )

        return PlasticType(**row) if row else None

    async def select_vendors(self) -> List[Vendor]:
        rows = await self._execute(
            "SELECT * FROM vendor",
            fetchall=True
        )

        return [Vendor(**row) for row in rows]

    async def select_vendor_by_id(self, color_id: int) -> Optional[Vendor]:
        row = await self._execute(
            """
            SELECT *
            FROM vendor
            WHERE id = %s
            LIMIT 1
            """,
            (color_id,),
            fetchone=True
        )

        return Vendor(**row) if row else None

    async def select_vendor_by_name(self, name: str) -> Vendor:
        row = await self._execute(
            """
            SELECT *
            FROM vendor
            WHERE name = %s
            """,
            (name,),
            fetchone=True
        )

        return Vendor(**row) if row else None

    async def add_vendor(self, vendor: Vendor) -> Vendor:
        row = await self._execute(
            """
            INSERT INTO vendor(name)
            VALUES (%s)
            RETURNING *
            """,
            (vendor.name,),
            fetchone=True
        )

        return Vendor(**row)

    async def select_statuses(self) -> List[Status]:
        rows = await self._execute(
            "SELECT * FROM status",
            fetchall=True
        )

        return [Status(**row) for row in rows]

    async def select_status_by_name(self, name: str) -> Optional[Status]:
        row = await self._execute(
            """
            SELECT *
            FROM status
            WHERE name = %s
            """,
            (name.lower(),),
            fetchone=True
        )

        return Status(**row) if row else None

    async def select_status_by_id(self, status_id: int) -> Optional[Status]:
        row = await self._execute(
            """
            SELECT *
            FROM status
            WHERE id = %s
            """,
            (status_id,),
            fetchone=True
        )

        return Status(**row) if row else None

    async def select_plastic(self) -> List[Plastic]:
        rows = await self._execute(
            "SELECT * FROM plastic",
            fetchall=True
        )

        return [Plastic(**row) for row in rows]

    async def select_plastic_by_color(self, color: Color) -> List[Plastic]:
        rows = await self._execute(
            """
            SELECT *
            FROM plastic
            WHERE color_id = %s
            """,
            (color.id,),
            fetchall=True
        )

        return [Plastic(**row) for row in rows]

    async def select_plastic_by_color_type(self, plastic_type: int, color_id: int) -> List[Plastic]:
        rows = await self._execute(
            """
            SELECT *
            FROM plastic
            WHERE color_id = %s AND plastic_type_id = %s
            """,
            (color_id, plastic_type,),
            fetchall=True
        )

        return [Plastic(**row) for row in rows]

    async def select_plastic_by_type(
        self,
        plastic_type: PlasticType
    ) -> List[Plastic]:

        rows = await self._execute(
            """
            SELECT *
            FROM plastic
            WHERE plastic_type_id = %s
            """,
            (plastic_type.id,),
            fetchall=True
        )

        return [Plastic(**row) for row in rows]

    async def select_plastic_by_id(self, plastic_id: int) -> Optional[Plastic]:
        row = await self._execute(
            """
            SELECT *
            FROM plastic
            WHERE id = %s
            LIMIT 1
            """,
            (plastic_id,),
            fetchone=True
        )

        return Plastic(**row) if row else None

    async def add_plastic(self, plastic: Plastic) -> Plastic:
        row = await self._execute(
            """
            INSERT INTO plastic(
                color_id,
                plastic_type_id,
                vendor_id,
                kg_left
            )
            VALUES (%s, %s, %s, %s)
            RETURNING *
            """,
            (
                plastic.color_id,
                plastic.plastic_type_id,
                plastic.vendor_id,
                plastic.kg_left
            ),
            fetchone=True
        )

        return Plastic(**row)

    async def update_plastic(self, updated: Plastic) -> Plastic:
        row = await self._execute(
            """
            UPDATE plastic
            SET
                color_id = %s,
                plastic_type_id = %s,
                vendor_id = %s,
                kg_left = %s
            WHERE id = %s
            RETURNING *
            """,
            (
                updated.color_id,
                updated.plastic_type_id,
                updated.vendor_id,
                updated.kg_left,
                updated.id
            ),
            fetchone=True
        )

        return Plastic(**row)

    async def delete_plastic(self, plastic_id: int) -> Plastic:
        if plastic_id == 0:
            raise NoAccess('Undeletable plastic')

        await self._execute(
            """
            UPDATE printing_job
            SET plastic_id = 0
            WHERE plastic_id = %s
            RETURNING *
            """,
            (plastic_id,)
        )

        row = await self._execute(
            """
            DELETE FROM plastic
            WHERE id = %s
            RETURNING *
            """,
            (plastic_id,),
            fetchone=True
        )

        return Plastic(**row)

    async def select_printing_jobs(
        self,
        start_timestamp: int,
        end_timestamp: int,
        status_filter=None,
        page = 1,
        page_size = 10
    ) -> List[PrintJob]:
        page_size = min(int(page_size), self.max_page_size)
        start_timestamp = datetime.fromtimestamp(start_timestamp)
        end_timestamp = datetime.fromtimestamp(end_timestamp)
        page = (max(int(page), 0) - 1) * page_size

        query = f"""
            SELECT *
            FROM printing_job
            WHERE 
            creation_date BETWEEN %s AND %s 
            AND is_hidden = false
            {('AND ' + 'status_id = ' + str(status_filter)) if status_filter else ''}
            ORDER BY id DESC
            LIMIT %s OFFSET %s
            """

        rows = await self._execute(
            query,
            (
                start_timestamp,
                end_timestamp,
                page_size,
                page
            ),
            fetchall=True
        )

        output = []
        for row in rows:
            ot = PrintJob(**row)
            ot.creation_date = int(ot.creation_date.timestamp())
            ot.estimated_end_date = int(ot.estimated_end_date.timestamp())
            output.append(ot)
        return output

    async def select_all_printing_jobs(
        self,
        start_timestamp: int,
        end_timestamp: int
    ) -> List[PrintJob]:
        start_timestamp = datetime.fromtimestamp(start_timestamp)
        end_timestamp = datetime.fromtimestamp(end_timestamp)

        query = f"""
            SELECT *
            FROM printing_job
            WHERE 
            creation_date BETWEEN %s AND %s 
            AND status_id IN (1, 3, 4)
            """

        rows = await self._execute(
            query,
            (
                start_timestamp,
                end_timestamp,
            ),
            fetchall=True
        )

        output = []
        for row in rows:
            ot = PrintJob(**row)
            ot.creation_date = int(ot.creation_date.timestamp())
            ot.estimated_end_date = int(ot.estimated_end_date.timestamp())
            output.append(ot)
        return output

    async def select_printing_jobs_by_issuer(
        self,
        start_timestamp: datetime,
        end_timestamp: datetime,
        issuer_id: int,
        status_filter=None,
        page=1,
        page_size=10
    ) -> List[PrintJob]:
        page_size = min(int(page_size), self.max_page_size)
        page = max(int(page) - 1, 0) * page_size
        start_timestamp = datetime.fromtimestamp(start_timestamp)
        end_timestamp = datetime.fromtimestamp(end_timestamp)

        query = f"""
            SELECT *
            FROM printing_job
            WHERE
                creation_date BETWEEN %s AND %s
                AND issuer_id = %s
                AND is_hidden = false {('AND ' + 'status_id = ' + str(status_filter)) if status_filter else ''}
            ORDER BY id DESC
            LIMIT %s OFFSET %s
            """

        rows = await self._execute(
            query,
            (
                start_timestamp,
                end_timestamp,
                issuer_id,
                page_size,
                int(page)
            ),
            fetchall=True
        )

        output = []
        for row in rows:
            ot = PrintJob(**row)
            ot.creation_date = int(ot.creation_date.timestamp())
            ot.estimated_end_date = int(ot.estimated_end_date.timestamp())
            output.append(ot)
        return output

    async def select_printing_job_by_id(self, job_id: int) -> Optional[PrintJob]:
        row = await self._execute(
            """
            SELECT *
            FROM printing_job
            WHERE
                id = %s
            LIMIT 1
            """,
            (job_id,),
            fetchall=True
        )
        row = row[0]
        output = PrintJob(**row) if row else None
        if output:
            output.creation_date = int(output.creation_date.timestamp())
            output.estimated_end_date = int(output.estimated_end_date.timestamp())
        return output

    async def add_printing_job(self, printing_job: PrintJob) -> PrintJob:
        printing_job.creation_date = datetime.fromtimestamp(printing_job.creation_date)
        printing_job.estimated_end_date = datetime.fromtimestamp(printing_job.estimated_end_date)
        row = await self._execute(
            """
            INSERT INTO printing_job(
                model_file_path,
                density,
                project_id,
                creation_date,
                estimated_end_date,
                plastic_id,
                description,
                issuer_id,
                status_id,
                required_amount,
                ready_amount,
                used_plastic
            )
            VALUES (
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s
            )
            RETURNING *
            """,
            (
                printing_job.model_file_path,
                printing_job.density,
                printing_job.project_id,
                printing_job.creation_date,
                printing_job.estimated_end_date,
                printing_job.plastic_id,
                printing_job.description,
                printing_job.issuer_id,
                printing_job.status_id,
                printing_job.required_amount,
                printing_job.ready_amount,
                printing_job.used_plastic
            ),
            fetchone=True
        )

        output = PrintJob(**row)
        output.creation_date = int(output.creation_date.timestamp())
        output.estimated_end_date = int(output.estimated_end_date.timestamp())
        return output

    async def delete_printing_job(self, job_id: int) -> PrintJob:
        row = await self._execute(
            """
            UPDATE printing_job
            SET
                is_hidden = true,
                status_id = CASE
                    WHEN status_id NOT IN (1, 3)
                    THEN 2
                    ELSE status_id
                END
            WHERE id = %s
            RETURNING *
            """,
            (job_id,),
            fetchone=True
        )
        output = PrintJob(**row)
        output.creation_date = int(output.creation_date.timestamp())
        output.estimated_end_date = int(output.estimated_end_date.timestamp())
        return output

    async def update_printing_job(
            self,
            request: PrintingJobPatchModel
    ) -> PrintJob:
        estimated_end_date = datetime.fromtimestamp(request.estimated_end_date)
        row = await self._execute(
            f"""
            UPDATE printing_job
            SET 
                estimated_end_date = %s,
                required_amount = %s,
                used_plastic = %s,
                ready_amount = %s{(",status_id=" + str(request.status_name)) if request.status_name else ''}
            WHERE id = %s
            RETURNING *
            """,
            (
                estimated_end_date,
                request.required_amount,
                request.used_plastic,
                request.ready_amount,
                request.id
            ),
            fetchone=True
        )

        output = PrintJob(**row)
        output.creation_date = int(output.creation_date.timestamp())
        output.estimated_end_date = int(output.estimated_end_date.timestamp())
        return output

    async def close(self):
        self.connection.close()


if __name__ == '__main__':
    postgre_client = PostgresDbClient()
    new_user = PrintUser(-1, "Владімір", "0633281388", False)
    postgre_client.add_user(new_user)
    print(postgre_client.select_statuses())
