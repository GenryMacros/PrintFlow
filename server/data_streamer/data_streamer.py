import asyncio
import json

from starlette.concurrency import iterate_in_threadpool
from starlette.responses import StreamingResponse

from server.verification_layer.jwt.jwt_manager import JWTManager


class DataStreamer:
    INSTANCE = None

    def __init__(self, admin_phone: str):
        self.connected_clients: dict[str, list[asyncio.Queue]] = {}
        self.jwt_manager = JWTManager.get_instance()
        self.admin_phone = admin_phone

    @classmethod
    def get_isntance(cls, admin_phone: str = ""):
        if not cls.INSTANCE:
            cls.INSTANCE = DataStreamer(admin_phone)
        return cls.INSTANCE

    async def event_stream(self, phone: str, queue: asyncio.Queue):
        try:
            while True:
                try:
                    data = await asyncio.wait_for(queue.get(), timeout=30)
                    yield f"data: {json.dumps(data)}\n\n"
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
        finally:
            if queue in self.connected_clients.get(phone, []):
                self.connected_clients[phone].remove(queue)
            if self.connected_clients.get(phone, None):
                del self.connected_clients[phone]

    async def form_responce(self, auth_token: str):
        payload = self.jwt_manager.decode(auth_token)
        queue = asyncio.Queue()
        self.connected_clients.setdefault(payload["phone"], []).append(queue)

        async def stream():
            async for chunk in self.event_stream(payload["phone"], queue):
                yield chunk

        return StreamingResponse(
            content=stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache",
                     "X-Accel-Buffering": "no",
                     "Connection": "keep-alive"}
        )

    async def notify_job_owner(self, job_id: int, new_status: str, issuer_phone: str):
        queues = self.connected_clients.get(issuer_phone, [])
        if not queues:
            print(f"no user connected with given queue, {issuer_phone}")
        for queue in queues:
            await queue.put({"job_id": job_id, "new_status": new_status})
