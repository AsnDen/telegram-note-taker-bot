import contextlib
from typing import Self, TypedDict

from domain.exceptions import NotebookNotFoundError
from domain.notebook import Notebook, NotebookJson


class UserJson(TypedDict):
    notebooks: dict[int, NotebookJson]
    selected_notebook: int
    next_id: int


class User:
    def __init__(
        self,
        user_id: int,
        notebooks: dict[int, Notebook] | None = None,
        selected_notebook: int | None = None,
        next_id: int = 1,
    ) -> None:
        self.user_id: int = user_id

        self._notebooks: dict[int, Notebook] = {}
        self._names_index: dict[str, Notebook] = {}
        if notebooks is not None:
            self._notebooks = notebooks
            self._names_index = {}
            for notebook in self._notebooks.values():
                self._names_index[notebook.name] = notebook

        self._selected_notebook: None | Notebook = None

        if selected_notebook == 0:
            pass
        elif selected_notebook is not None:
            with contextlib.suppress(KeyError):
                self._selected_notebook = self._notebooks[selected_notebook]

        self._next_id: int = next_id

    def create_notebook(self, notebook: Notebook) -> Notebook:
        notebook.notebook_id = self._next_id

        self._notebooks[notebook.notebook_id] = notebook
        self._names_index[notebook.name] = notebook

        self._next_id += 1
        return notebook

    def get_notebook(self, notebook_data: int | str) -> Notebook:
        if isinstance(notebook_data, int):
            notebook = self._notebooks.get(notebook_data, None)
        else:
            notebook = self._names_index.get(notebook_data, None)

        if notebook is None:
            raise NotebookNotFoundError(notebook_data)

        return notebook

    def update_notebook(self, notebook: Notebook) -> None:
        old_notebook = self.get_notebook(notebook.notebook_id)

        if old_notebook.name != notebook.name:
            del self._names_index[old_notebook.name]

        self._notebooks[notebook.notebook_id] = notebook
        self._names_index[notebook.name] = notebook

    def delete_notebook(self, notebook_data: int | str) -> Notebook:
        notebook = self.get_notebook(notebook_data)

        _ = self._notebooks.pop(notebook.notebook_id)
        _ = self._names_index.pop(notebook.name)
        return notebook

    def get_all_notebooks(self) -> tuple[Notebook, ...]:
        return tuple(self._notebooks.values())

    @property
    def selected_notebook(self) -> Notebook | None:
        return self._selected_notebook

    @selected_notebook.setter
    def selected_notebook(self, notebook: Notebook) -> None:
        if notebook not in self._notebooks.values():
            raise NotebookNotFoundError(notebook.name)
        self._selected_notebook = notebook

    def json(self) -> UserJson:
        selected_notebook_id = (
            0
            if self._selected_notebook is None
            else self._selected_notebook.notebook_id
        )
        data: UserJson = {
            "notebooks": {},
            "selected_notebook": selected_notebook_id,
            "next_id": self._next_id,
        }

        notebooks_dict = data["notebooks"]

        for notebook_id, notebook in self._notebooks.items():
            notebooks_dict[notebook_id] = notebook.json()[notebook_id]

        return data

    @classmethod
    def from_json(cls, user_json: UserJson, user_id: int) -> Self:
        selected_notebook = user_json["selected_notebook"]
        next_id = user_json["next_id"]
        notebooks_data = user_json["notebooks"]

        notebooks: dict[int, Notebook] = {}
        for notebook_key, notebook_json in notebooks_data.items():
            notebook_id = int(notebook_key)
            notebook = Notebook.from_json(notebook_json, notebook_id)
            notebooks[notebook_id] = notebook

        return cls(user_id, notebooks, selected_notebook, next_id)
