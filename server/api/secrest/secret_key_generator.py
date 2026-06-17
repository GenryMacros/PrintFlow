import json
import os
import secrets
import string
import time
from dataclasses import dataclass


@dataclass
class SecretCache:
    last_time_generated: float
    key: str


class SecretKeyGenerator:
    def __init__(self, length):
        self.token_update_interval = 60 * 60 * 24 * 14
        self.length = max(length, 8)
        self.cache: SecretCache | None = None

        self.secrets_cache_path = os.environ.get("SECRETS_CACHE_FILE", "secrets_cache.json")
        if not os.path.exists(self.secrets_cache_path):
            self.cache = None
            print(f"{type(self).__name__}: Path provided to secrets not found {self.secrets_cache_path }")
        else:
            try:
                with open(self.secrets_cache_path, "r") as f:
                    data = json.load(f)
                    self.cache = SecretCache(**data)
                    if time.time() - self.token_update_interval > self.cache.last_time_generated:
                        self.cache = None
            except json.decoder.JSONDecodeError:
                print(f"{type(self).__name__}: Failed to parse secrets cache {self.secrets_cache_path}")
                self.cache = None

    def generate_secret_key(self) -> str:
        if self.cache and time.time() - self.cache.last_time_generated > self.token_update_interval:
            print(f"{type(self).__name__}: Current secret key is still valid, using it")
            return self.cache.key

        alphabet = (
            string.ascii_uppercase +
            string.ascii_lowercase +
            string.digits +
            string.punctuation
        )

        key = [
            secrets.choice(string.ascii_uppercase),
            secrets.choice(string.ascii_lowercase),
            secrets.choice(string.digits),
            secrets.choice(string.punctuation),
        ]

        key += [secrets.choice(alphabet) for _ in range(self.length  - 4)]

        secrets.SystemRandom().shuffle(key)

        key = ''.join(key)
        print(f"{type(self).__name__}: Generated new secret key")
        if self.cache is None:
            self.cache = SecretCache(time.time(), key)
            with open(self.secrets_cache_path, "w") as f:
                json.dump(self.cache.__dict__, f)

        return key

    def get_key(self) -> str | None:
        if not self.cache:
            return None
        return self.cache.key
