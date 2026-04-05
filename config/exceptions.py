class EnvFileNotFoundError(Exception):
    def __init__(self) -> None:
        super().__init__(".env file is not found.")


class APIKeyNotFoundError(Exception):
    def __init__(self) -> None:
        super().__init__("API_KEY is not found.")


class StoragePathNotFoundError(Exception):
    def __init__(self) -> None:
        super().__init__("STORAGE_PATH is not found.")
