class NotebookNotFoundError(Exception):
    def __init__(self, notebook_data: str | int) -> None:
        if isinstance(notebook_data, str):
            super().__init__(f"Notebook '{notebook_data}' is not found.")
        else:
            super().__init__(f"Notebook with id {notebook_data} is not found.")


class NotebookEmptyNameError(Exception):
    def __init__(self) -> None:
        super().__init__("Notebook name must not be empty.")


class NoteAlreadyExistsError(Exception):
    def __init__(self, name: str) -> None:
        super().__init__(f"Note with name '{name}' already exists.")


class NoteNotFoundError(Exception):
    def __init__(self, note_data: str | int) -> None:
        if isinstance(note_data, str):
            super().__init__(f"Note with name '{note_data}' is not found.")
        else:
            super().__init__(f"Note with id {note_data} is not found.")


class NotATaskError(Exception):
    def __init__(self, note_data: str | int) -> None:
        if isinstance(note_data, str):
            super().__init__(f"Note with name '{note_data}' is not a task.")
        else:
            super().__init__(f"Note with id {note_data} is not a task.")
