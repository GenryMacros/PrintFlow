from server.models.api_caller import ApiCallerModel

from server.verification_layer.jwt.jwt_manager import JWTManager


class JWTInvalid(Exception):
    pass

class NoAccess(Exception):
    def __init__(self, message="You dont have access to this resource"):
        super().__init__(message)


class VerificationLayer:
    def __init__(self):
        self.jwt_manager = JWTManager.get_instance()

    async def decode_token(self, token: str) -> ApiCallerModel:
        is_valid = self.jwt_manager.verify(token)
        if not is_valid:
            raise JWTInvalid("Provided token is invalid")
        decoded = self.jwt_manager.decode(token)
        return ApiCallerModel(issuer_id=decoded["user_id"], issuer_name=decoded["name"],
                              phone=decoded["phone"], is_admin=decoded["is_admin"])

    def verify_admin(self, caller_model: ApiCallerModel):
        if not caller_model.is_admin:
            raise NoAccess("You dont have access to this resource")
