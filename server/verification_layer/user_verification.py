from server.business_layer.user_business import UserBusinessLayer
from server.db.db_client import DbClient
from server.models.print_user import PrintUserModel
from server.verification_layer.verification_layer import VerificationLayer, JWTInvalid


class UserVerificationLayer(VerificationLayer):
    def __init__(self, db_client: DbClient):
        super().__init__()
        self.user_business = UserBusinessLayer(db_client)

    async def login(self, phone_number: str) -> PrintUserModel:
        user_by_phone = await self.user_business.select_user_by_phone(phone_number)
        new_token = await self.jwt_manager.encode(
            user_by_phone.phone, user_by_phone.name, user_by_phone.is_admin, user_by_phone.id
        )
        output = PrintUserModel(id=user_by_phone.id,
                                name=user_by_phone.name,
                                phone=user_by_phone.phone,
                                is_admin=user_by_phone.is_admin,
                                token=new_token)
        return output

    async def refresh_token(self, access_token: str, user: PrintUserModel) -> str:
        decoded_token = self.jwt_manager.decode_safe(access_token)
        if not decoded_token:
            raise JWTInvalid("Invalid token")

        if user.phone != decoded_token["phone"] or \
           user.is_admin != decoded_token["is_admin"] or \
           user.name != decoded_token["name"] or \
           user.id != decoded_token["user_id"]:
            raise JWTInvalid("Invalid token")

        new_token = self.jwt_manager.encode(
            user.phone, user.name, user.is_admin, user.id
        )
        return new_token

    async def add_user(self, new_user: PrintUserModel) -> PrintUserModel:
        raise NotImplementedError
    