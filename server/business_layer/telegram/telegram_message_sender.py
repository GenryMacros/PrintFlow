import os
import json
import requests
from pathlib import Path


ROOT_DIR = Path(__file__).parent


class TelegramMessageSender:
    INSTANCE = None

    def __init__(self, config_path: str = None):
        if not config_path:
            config_path = os.path.join(ROOT_DIR, 'config.json')
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)

        self.bot_token = config["bot_token"]
        self.chat_id = config["chat_id"]

    @classmethod
    def get_instance(cls, config_path: str = None):
        if not cls.INSTANCE:
            cls.INSTANCE = TelegramMessageSender(config_path)
        return cls.INSTANCE

    def send_message(self, message: str) -> bool:
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"

        response = requests.post(
            url,
            json={
                "chat_id": self.chat_id,
                "text": message
            },
            timeout=10
        )

        response.raise_for_status()

        result = response.json()
        return result.get("ok", False)


if __name__ == '__main__':
    print(ROOT_DIR)
    #sender = TelegramMessageSender()
    #sender.send_message("Hello")