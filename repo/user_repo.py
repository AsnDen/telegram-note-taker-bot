import contextlib
import json
from pathlib import Path
from typing import cast

from config import Config
from domain import User, UserJson
from repo import UserNotFoundError


class UserRepository:
    def __init__(self, config: Config) -> None:
        self._users: dict[int, User] = {}
        self.path: Path = Path(config.storage_path)

    def get(self, user_id: int) -> User:
        try:
            return self._users[user_id]
        except KeyError:
            raise UserNotFoundError(user_id) from KeyError

    def add(self, user: User) -> None:
        if user.user_id in self._users:
            return

        path = self.path / Path(f"{user.user_id}/notes.json")
        path.parent.mkdir(exist_ok=True, parents=True)
        path.touch(exist_ok=True)

        data: UserJson | None = None
        with (
            path.open("r", encoding="UTF-8") as file,
            contextlib.suppress(json.JSONDecodeError),
        ):
            data = cast("UserJson", json.load(file))

        if data is None:
            self._users[user.user_id] = user
            return

        user = User.from_json(data, user.user_id)
        self._users[user.user_id] = user

    def save_data(self, user_id: int) -> None:
        user = self._users[user_id]
        json_path = self.path / Path(f"{user_id}/notes.json")
        temp_path = self.path / Path(f"{user_id}/notes.tmp")
        temp_path.parent.mkdir(exist_ok=True, parents=True)
        temp_path.touch(exist_ok=True)
        with temp_path.open("w", encoding="UTF-8") as file:
            file.writelines(json.dumps(user.json(), indent=4))
        _ = temp_path.replace(json_path)
