import os
from dataclasses import dataclass
from pathlib import Path
from typing import Self

import dotenv

from config.exceptions import (
    APIKeyNotFoundError,
    EnvFileNotFoundError,
    StoragePathNotFoundError,
)


@dataclass
class Config:
    api_key: str
    storage_path: Path

    @classmethod
    def from_env(cls) -> Self:
        root_dir = Path(__file__).parent.parent
        env_path = root_dir / ".env"

        if not dotenv.load_dotenv(dotenv_path=env_path):
            raise EnvFileNotFoundError

        api_key = os.getenv("API_KEY")
        storage_path = os.getenv("STORAGE_PATH")

        if not storage_path:
            raise StoragePathNotFoundError
        if not api_key:
            raise APIKeyNotFoundError

        return cls(
            api_key=api_key,
            storage_path=Path(storage_path),
        )
