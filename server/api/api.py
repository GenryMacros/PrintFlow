import json
import os
import time
from pathlib import Path
from typing import Annotated

import uvicorn
import ipaddress
from fastapi import Request, UploadFile, File, Form, Query
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import StreamingResponse, HTMLResponse

from server.api.secrest.secret_key_generator import SecretKeyGenerator
from server.data_streamer.data_streamer import DataStreamer
from server.db.postgre.postgre_db_client import PostgresDbClient
from server.models.color import ColorListModel
from server.models.palstic import PlasticModel
from server.models.plastic_list import PlasticListModel
from server.models.plastic_type import PlasticTypeListModel
from server.models.print_user import PrintUserModel
from server.models.printing_job import PrintingJobModel, PrintingJobPatchModel, PrintingCsvModel
from server.models.printing_job_list import PrintingJobList
from server.models.project import ProjectListModel, ProjectModel
from server.models.status import StatusListModel
from server.models.vendor import VendorListModel
from server.utils.get_ip import get_ip
from server.verification_layer.general_data_repository import GeneralVerification
from server.verification_layer.plastic_verification import PlasticVerification
from server.verification_layer.printing_job_verification import PrintingJobVerificationLayer
from server.verification_layer.user_verification import UserVerificationLayer
from server.verification_layer.verification_layer import JWTInvalid, NoAccess


ROOT_DIR = Path(__file__).parent.parent.parent
a = 0

os.environ["FILE_SAVE_PATH"] = os.path.join(ROOT_DIR, "downloads")


app = FastAPI()
db_client = PostgresDbClient()

general_entry_level = GeneralVerification(db_client)
plastic_entry_level = PlasticVerification(db_client)
printing_job_entry_level = PrintingJobVerificationLayer(db_client)
user_entry_level = UserVerificationLayer(db_client)
data_streamer = DataStreamer.get_isntance("0633281388")

port = int(os.environ.get("SERVICE_PORT", "7888"))
html_page_path = os.path.join(Path(__file__).parent.parent.parent, "front", "index.html")
with open(html_page_path) as f:
    html = f.read()

ALLOWED = [
    ipaddress.ip_network("192.168.1.0/24"),
    ipaddress.ip_network("127.0.0.0/8"),
]

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


'''
@app.middleware("http")
async def local_network_only(request: Request, call_next):
    client_ip = request.client.host

    ip = ipaddress.ip_address(client_ip)
    if not any([ip in allowed for allowed in ALLOWED]):
        return JSONResponse(
            status_code=403,
            content={"detail": "Access denied"}
        )

    return await call_next(request)
'''

app.middleware("https")
async def strip_domain_prefix(request: Request, call_next):
    prefix = "/example.com.us"

    if request.url.path.startswith(prefix):
        request.scope["path"] = request.scope["path"][len(prefix):]
        request.scope["raw_path"] = request.scope["path"].encode("utf-8")

    return await call_next(request)

@app.get("/", response_class=HTMLResponse)
async def root():
    api_url = f"https://pf.usc.com.ua"

    with open(html_page_path, encoding='utf-8') as f:
        html = f.read()

    html = html.replace("__API_URL__", api_url)

    return HTMLResponse(html)


@app.post("/login", status_code=200, response_model=PrintUserModel)
async def login(request: Request):
    try:
        body = await request.json()
        if not body.get("phone", ""):
            return JSONResponse(status_code=400, content={"detail": "phone is required"})

        user = await user_entry_level.login(body["phone"])
        return user
    except json.JSONDecodeError as e:
        return JSONResponse(status_code=400, content={"detail": "Invalid body"})
    except FileNotFoundError as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})


@app.post("/refresh", status_code=200)
async def refresh(request: Request):
    auth_header = request.headers.get("authorization").replace("Bearer ", "")
    try:
        body = await request.json()
        user = PrintUserModel.model_validate(body)
        new_token = await user_entry_level.refresh_token(auth_header, user)
        return {"new_token": new_token}
    except ValidationError as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})
    except JWTInvalid as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})


@app.post("/add_user", status_code=200, response_model=PrintUserModel)
async def add_user(request: Request):
    return JSONResponse(status_code=400, content={"detail": "Not implemented"})


@app.get("/events")
async def sse_endpoint(token: str = Query(...)):
    auth_header = token.replace("Bearer ", "")
    return await data_streamer.form_responce(auth_header)


@app.post("/printing_job", status_code=200, response_model=PrintingJobModel)
async def printing_job(request: Request,
                    file: UploadFile = File(...),
                    model_file_name: str = Form(...),
                    density: str = Form(...),
                    project_name: str = Form(...),
                    creation_date: str = Form(...),
                    estimated_end_date: str = Form(...),
                    description: Annotated[str | None, Form()] = None,
                    status_name: str = Form(...),
                    required_amount: int = Form(...),
                    plastic_color = Form(...),
                    plastic_type = Form(...)):
    auth_header = request.headers.get("authorization").replace("Bearer ", "")
    try:
        file_read =  await file.read()
        plastic = PlasticModel(
            color = plastic_color,
            vendor = "",
            type = plastic_type,
            kg_left = 1,
            id = -1
        )
        printing_job = PrintingJobModel(
            density = density,
            model_file_name = model_file_name,
            project_name = project_name,
            creation_date = int(creation_date),
            estimated_end_date = int(estimated_end_date),
            description = description if description else "",
            issuer_phone = "",
            status_name = status_name,
            required_amount = int(required_amount),
            file=file_read,
            plastic = plastic
        )
        new_job = await printing_job_entry_level.add_printing_job(auth_header, printing_job)
        new_job.file = None
        return new_job
    except ValidationError as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})
    except JWTInvalid as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})


@app.patch("/printing_job", status_code=200, response_model=PrintingJobModel)
async def printing_job_patch(request: Request):
    auth_header = request.headers.get("authorization").replace("Bearer ", "")
    try:
        body = await request.json()
        request = PrintingJobPatchModel.model_validate(body)
        patched_job = await printing_job_entry_level.change_printing_job(auth_header, request)
        return patched_job
    except ValidationError as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})
    except JWTInvalid as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})
    except NoAccess as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})


@app.get("/printing_job", status_code=200, response_model=PrintingJobList)
async def printing_job(request: Request):
    auth_header = request.headers.get("authorization").replace("Bearer ", "")
    params = request.query_params

    try:
        issuer = params.get("issuer", "")
        printing_job_id = params.get("id", "")
        start = params.get("start", "")
        end = params.get("end", "")
        status_filter = params.get("status_filter", None)
        page = params.get("page", 1)
        page_size = params.get("page_size", 20)
        if printing_job_id:
            printing_jobs = await printing_job_entry_level.printing_job_by_id(auth_header, int(printing_job_id))
            return PrintingJobList(data=[printing_jobs])

        if not start or not end:
            start = 0
            end = time.time() + 60 * 60 * 24

        if issuer:
            printing_jobs = await printing_job_entry_level.printing_jobs_by_issuer(auth_header,
                                                                             int(start),
                                                                             int(end),
                                                                             int(issuer),
                                                                             status_filter=status_filter,
                                                                             page=page,
                                                                             page_size=page_size)
            return PrintingJobList(data=printing_jobs)
        else:
            printing_jobs = await printing_job_entry_level.printing_jobs(auth_header,
                                                                   int(start),
                                                                   int(end),
                                                                   status_filter=status_filter,
                                                                   page = page,
                                                                   page_size = page_size)

            return PrintingJobList(data=printing_jobs)
    except JWTInvalid as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})
    except NoAccess as e:
        return JSONResponse(status_code=403, content={"detail": "Access denied"})


@app.get("/printing_job/csv", status_code=200, response_model=PrintingCsvModel)
async def printing_job_csv(request: Request):
    auth_header = request.headers.get("authorization").replace("Bearer ", "")
    params = request.query_params

    try:
        start = params.get("start", "")
        end = params.get("end", "")

        if not start or not end:
            start = 0
            end = time.time() + 60 * 60 * 24

        csv_data = await printing_job_entry_level.printing_jobs_csv(auth_header, int(start), int(end))
        return PrintingCsvModel(csv_data=csv_data)
    except JWTInvalid as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})
    except NoAccess as e:
        return JSONResponse(status_code=403, content={"detail": "Access denied"})


@app.delete("/printing_job", status_code=200)
async def printing_job_delete(request: Request):
    auth_header = request.headers.get("authorization").replace("Bearer ", "")
    try:
        body = await request.json()
        if not body.get("id", ""):
            return JSONResponse(status_code=400, content={"detail": "id is required"})
        deleted = await printing_job_entry_level.delete_printing_job(auth_header, body["id"])
        return deleted
    except JWTInvalid as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})
    except NoAccess as e:
        return JSONResponse(status_code=403, content={"detail": "Access denied"})


@app.get("/plastic", status_code=200, response_model=PlasticListModel)
async def plastic_get(request: Request):
    auth_header = request.headers.get("authorization").replace("Bearer ", "")
    try:
        plastic = await plastic_entry_level.plastic(auth_header)
        return PlasticListModel(data=plastic)
    except JWTInvalid as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})
    except NoAccess as e:
        return JSONResponse(status_code=403, content={"detail": "Access denied"})


@app.post("/plastic", status_code=200, response_model=PlasticModel)
async def plastic_post(request: Request):
    auth_header = request.headers.get("authorization").replace("Bearer ", "")
    try:
        body = await request.json()
        plastic = PlasticModel.model_validate(body)
        patched_plastic = await plastic_entry_level.add_new_plastic(auth_header, plastic)
        return patched_plastic
    except ValidationError as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})
    except JWTInvalid as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})
    except NoAccess as e:
        return JSONResponse(status_code=403, content={"detail": "Access denied"})


@app.delete("/plastic", status_code=200, response_model=PlasticModel)
async def plastic_delete(request: Request):
    auth_header = request.headers.get("authorization").replace("Bearer ", "")
    try:
        body = await request.json()
        if not body.get("id", ""):
            return JSONResponse(status_code=400, content={"detail": "id is required"})
        patched_plastic = await plastic_entry_level.remove_plastic(auth_header, body["id"])
        return patched_plastic
    except JWTInvalid as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})
    except NoAccess as e:
        return JSONResponse(status_code=403, content={"detail": "Access denied"})
    except TypeError as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})


@app.patch("/plastic", status_code=200, response_model=PlasticModel)
async def plastic_patch(request: Request):
    auth_header = request.headers.get("authorization").replace("Bearer ", "")
    try:
        body = await request.json()
        plastic = PlasticModel.model_validate(body)
        patched_plastic = await plastic_entry_level.update_plastic_amount(auth_header, plastic)
        return patched_plastic
    except ValidationError as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})
    except JWTInvalid as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})
    except NoAccess as e:
        return JSONResponse(status_code=403, content={"detail": "Access denied"})


@app.get("/plastic/vendor", status_code=200, response_model=VendorListModel)
async def plastic_vendor_get(request: Request):
    auth_header = request.headers.get("authorization").replace("Bearer ", "")
    try:
        found_vendors = await plastic_entry_level.vendors(auth_header)
        return VendorListModel(data=found_vendors)
    except JWTInvalid as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})


@app.get("/plastic/color", status_code=200, response_model=ColorListModel)
async def plastic_color_get(request: Request):
    auth_header = request.headers.get("authorization").replace("Bearer ", "")
    try:
        found_colors = await plastic_entry_level.plastic_colors(auth_header)
        return ColorListModel(data=found_colors)
    except JWTInvalid as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})


@app.get("/plastic/type", status_code=200, response_model=PlasticTypeListModel)
async def plastic_type_get(request: Request):
    auth_header = request.headers.get("authorization").replace("Bearer ", "")
    #
    try:
        found_plastics = await plastic_entry_level.plastic_types(auth_header)
        return PlasticTypeListModel(data=found_plastics)
    except JWTInvalid as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})


@app.get("/general/statuses", status_code=200, response_model=StatusListModel)
async def general_statuses_get(request: Request):
    auth_header = request.headers.get("authorization").replace("Bearer ", "")
    try:
        found_projects = await general_entry_level.select_statuses(auth_header)
        return StatusListModel(data=found_projects)
    except JWTInvalid as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})


@app.get("/general/project", status_code=200, response_model=ProjectListModel)
async def general_projects_get(request: Request):
    auth_header = request.headers.get("authorization").replace("Bearer ", "")
    try:
        found_projects = await general_entry_level.select_projects(auth_header)
        return ProjectListModel(data=found_projects)
    except JWTInvalid as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})


@app.delete("/general/project", status_code=200, response_model=ProjectModel)
async def general_projects_delete(request: Request):
    auth_header = request.headers.get("authorization").replace("Bearer ", "")
    try:
        body = await request.json()
        if not body.get("name", ""):
            return JSONResponse(status_code=400, content={"detail": "Name is required"})
        found_projects = await general_entry_level.delete_project(auth_header, body["name"])
        return found_projects
    except json.JSONDecodeError as e:
        return JSONResponse(status_code=400, content={"detail": "Invalid body"})
    except JWTInvalid as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})
    except NoAccess as e:
        return JSONResponse(status_code=403, content={"detail": "Access denied"})


@app.post("/general/project", status_code=200, response_model=ProjectModel)
async def general_projects_post(request: Request):
    auth_header = request.headers.get("authorization").replace("Bearer ", "")
    try:
        body = await request.json()
        if not body.get("name", ""):
            return JSONResponse(status_code=400, content={"detail": "Name is required"})
        found_projects = await general_entry_level.add_project(auth_header, body["name"])
        return found_projects
    except json.JSONDecodeError as e:
        return JSONResponse(status_code=400, content={"detail": "Invalid body"})
    except JWTInvalid as e:
        return JSONResponse(status_code=400, content={"detail": str(e)})
    except NoAccess as e:
        return JSONResponse(status_code=403, content={"detail": "Access denied"})


if __name__ == "__main__":
    from datetime import datetime
    secret_key = SecretKeyGenerator(length=32)
    # SECRETS_CACHE_FILE
    os.environ["JWT_SECRET_KEY"] = secret_key.generate_secret_key()
    print(f"Starting print service API at {get_ip()}:{port}...")

    uvicorn.run(app, host="0.0.0.0", port=port)
