from pydantic import BaseModel


class ApiCallerModel(BaseModel):
    issuer_id: int
    issuer_name: str
    phone: str
    is_admin: bool