from domain import Notebook, NoteType, User
from repo import UserRepository


class UserService:
    def __init__(self, repo: UserRepository) -> None:
        self.repo: UserRepository = repo

    def add_user(self, user: User) -> None:
        self.repo.add(user)

    def create_notebook(self, user_id: int, name: str) -> Notebook:
        user = self.repo.get(user_id)
        notebook = Notebook(0, name)
        notebook = user.create_notebook(notebook)
        self._save_data(user_id)
        return notebook

    def change_notebook_name(
        self, user_id: int, notebook_data: str | int, new_name: str
    ) -> None:
        user = self.repo.get(user_id)
        notebook = user.get_notebook(notebook_data)
        notebook.name = new_name
        self._save_data(user_id)
        user.update_notebook(notebook)

    def change_selected_notebook(self, user_id: int, notebook_data: str | int) -> None:
        user = self.repo.get(user_id)
        notebook = user.get_notebook(notebook_data)
        user.selected_notebook = notebook
        self._save_data(user_id)

    def merge_notebooks(
        self, user_id: int, notebook_data_1: str | int, notebook_data_2: str | int
    ) -> None:
        user = self.repo.get(user_id)
        notebook_1 = user.get_notebook(notebook_data_1)
        notebook_2 = user.get_notebook(notebook_data_2)
        for _, name, text, note_type, task_status in notebook_1.notes:
            _ = notebook_2.add_note(
                name, text, NoteType[note_type], task_status=task_status
            )
        selected_notebook = user.selected_notebook
        if selected_notebook is notebook_1:
            selected_notebook = None
        _ = user.delete_notebook(notebook_1.notebook_id)

    def delete_notebook(self, user_id: int, notebook_data: str | int) -> Notebook:
        user = self.repo.get(user_id)
        notebook = user.delete_notebook(notebook_data)
        self._save_data(user_id)
        return notebook

    def create_note(
        self,
        user_id: int,
        notebook_data: str | int,
        note_name: str,
        text: str,
        note_type: NoteType,
    ) -> None:
        user = self.repo.get(user_id)
        notebook = user.get_notebook(notebook_data)
        _ = notebook.add_note(note_name, text, note_type)
        self._save_data(user_id)

    def delete_note(
        self, user_id: int, notebook_data: str | int, note_data: str | int
    ) -> None:
        user = self.repo.get(user_id)
        notebook = user.get_notebook(notebook_data)
        _ = notebook.delete_note(note_data)
        self._save_data(user_id)

    def change_note(
        self,
        user_id: int,
        notebook_data: str | int,
        note_data: str | int,
        new_name: str,
        new_text: str,
    ) -> None:
        user = self.repo.get(user_id)
        notebook = user.get_notebook(notebook_data)
        _ = notebook.change_note(note_data, new_name, new_text)
        self._save_data(user_id)

    def change_task_status(
        self, user_id: int, notebook_data: str | int, note_data: str | int
    ) -> None:
        user = self.repo.get(user_id)
        notebook = user.get_notebook(notebook_data)
        notebook.change_task_status(note_data)
        self._save_data(user_id)

    def get_user_notebooks(self, user_id: int) -> tuple[Notebook, ...]:
        user = self.repo.get(user_id)
        return user.get_all_notebooks()

    def get_user_selected_notebook(self, user_id: int) -> Notebook | None:
        user = self.repo.get(user_id)
        return user.selected_notebook

    def get_user_notebook_content(
        self, user_id: int, notebook_data: str | int
    ) -> tuple[tuple[int, str, str, str, None | bool], ...] | None:
        user = self.repo.get(user_id)
        notebook = user.get_notebook(notebook_data)
        return notebook.notes

    def get_user_selected_notebook_note(
        self, user_id: int, notebook_data: str | int, note_data: str | int
    ) -> tuple[int, str, str, str, bool | None]:
        user = self.repo.get(user_id)
        notebook = user.get_notebook(notebook_data)
        return notebook.note(note_data)

    def get_user_notebook_last_edit_time(
        self, user_id: int, notebook_data: str | int
    ) -> str:
        user = self.repo.get(user_id)
        notebook = user.get_notebook(notebook_data)
        return notebook.last_edited

    def _save_data(self, user_id: int) -> None:
        self.repo.save_data(user_id)
