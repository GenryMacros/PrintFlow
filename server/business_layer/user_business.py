from server.db.db_client import DbClient
from server.models.print_user import PrintUserModel
from server.repository_layer.user_repository import UserRepository


class UserBusinessLayer:
    def __init__(self, db_client: DbClient):
        self.user_repo = UserRepository(db_client)

    async def select_user_by_phone(self, phone_number: str) -> PrintUserModel:
        return await self.user_repo.select_user_by_phone(phone_number)

