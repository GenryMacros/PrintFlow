from server.db.db_client import DbClient
from server.db.tables.print_user import PrintUser
from server.models.print_user import PrintUserModel


class UserRepository:
    def __init__(self, db_client: DbClient):
        self.db_client = db_client

    async def select_user_by_phone(self, phone: str) -> PrintUserModel:
        db_user = await self.db_client.select_user_by_phone(phone)
        if not db_user:
            raise FileNotFoundError(f"User with {phone} phone not found")
        return PrintUserModel(id=db_user.id,
                              name=db_user.name,
                              phone=db_user.phone,
                              is_admin=db_user.is_admin)

    async def select_user_by_id(self, user_id: int) -> PrintUserModel:
        db_user = await self.db_client.select_user_by_id(user_id)
        if not db_user:
            raise FileNotFoundError(f"User with {user_id} id not found")
        return PrintUserModel(id=db_user.id,
                              name=db_user.name,
                              phone=db_user.phone,
                              is_admin=db_user.is_admin)

    async def add_user(self, user: PrintUserModel) -> PrintUserModel:
        if user.is_admin:
            raise FileNotFoundError(f"Addition of new admins is forbidden")
        db_user = await self.db_client.add_user(PrintUser(
            -1, user.name, user.phone
        ))

        return PrintUserModel(id=db_user.id,
                              name=db_user.name,
                              phone=db_user.phone,
                              is_admin=db_user.is_admin)
