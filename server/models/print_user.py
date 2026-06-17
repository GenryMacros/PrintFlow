from pydantic import BaseModel


class PrintUserModel(BaseModel):
    id: int
    name: str
    phone: str
    is_admin: bool = False
    token: str = ""