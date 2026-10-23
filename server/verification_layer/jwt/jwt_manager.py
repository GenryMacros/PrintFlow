import os
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional

import jwt
from jwt import ExpiredSignatureError, InvalidTokenError


ONE_WEEK_HOURS = 24 * 7
ONE_MONTH_HOURS = ONE_WEEK_HOURS * 4

class JWTManager:
    INSTANCE = None

    def __init__(
        self,
        algorithm: str = "HS256",
        expiration_hours: int = ONE_MONTH_HOURS,
    ):
        self.secret_key = os.getenv("JWT_SECRET_KEY", "test_token")
        self.algorithm = algorithm
        self.expiration_hours = expiration_hours

    @classmethod
    def get_instance(cls):
        if not cls.INSTANCE:
            cls.INSTANCE = JWTManager()
        return cls.INSTANCE

    async def encode(
        self,
        user_phone: str,
        user_name: str,
        user_is_admin: bool,
        user_id: int,
    ) -> str:
        now = datetime.now(timezone.utc)

        payload = {
            "iat": now,
            "exp": now + timedelta(hours=self.expiration_hours),
            "phone": user_phone,
            "name": user_name,
            "is_admin": user_is_admin,
            "user_id": user_id,
        }

        token = jwt.encode(
            payload,
            self.secret_key,
            algorithm=self.algorithm,
        )

        return token

    def decode(self, token: str) -> Dict[str, Any]:
        payload = jwt.decode(
            token,
            self.secret_key,
            algorithms=[self.algorithm],
        )

        return payload

    def decode_safe(self, token: str) -> Optional[Dict[str, Any]]:
        try:
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm],
                options={
                    "verify_exp": False,
                },
            )
            return payload

        except InvalidTokenError:
            return None

    def verify(self, token: str) -> bool:
        try:
            jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm],
            )
            return True

        except ExpiredSignatureError:
            return False

        except InvalidTokenError:
            return False