from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Self, TypedDict, cast

from domain.exceptions import (
    NotATaskError,
    NoteAlreadyExistsError,
    NotebookEmptyNameError,
    NoteNotFoundError,
)
from domain.notes import BaseNote, BaseNoteJson, NoteType, Task


class NotebookJson(TypedDict):
    name: str
    notes: dict[int, BaseNoteJson]
    last_edited: str
    next_id: int


@dataclass
class Notebook:
    notebook_id: int
    _name: str
    _notes: dict[int, BaseNote] = field(kw_only=True, default_factory=dict)
    _names_index: dict[str, BaseNote] = field(kw_only=True, default_factory=dict)

    _last_edited: datetime = field(
        kw_only=True, default_factory=lambda: datetime.now(UTC)
    )
    _next_id: int = field(kw_only=True, default=1)

    def add_note(
        self,
        name: str,
        text: str,
        note_type: NoteType,
        *,
        task_status: bool | None = None,
    ) -> BaseNote:
        if name in self._names_index:
            raise NoteAlreadyExistsError(name)

        note_id = self._next_id
        self._next_id += 1

        note = note_type.create(note_id, name, text, task_status=task_status)
        self._notes[note.note_id] = note
        self._names_index[note.name] = note

        self._update_edit_time()
        return note

    def _get_note(self, note_data: int | str) -> BaseNote:
        if isinstance(note_data, int):
            note = self._notes.get(note_data)
        else:
            note = self._names_index.get(note_data)

        if note is None:
            raise NoteNotFoundError(note_data)

        return note

    def delete_note(self, note_data: int | str) -> BaseNote:
        note = self._get_note(note_data)

        _ = self._notes.pop(note.note_id)
        _ = self._names_index.pop(note.name)

        self._update_edit_time()
        return note

    def change_note(
        self, note_data: int | str, new_name: str, new_text: str
    ) -> BaseNote:
        note = self._get_note(note_data)
        note.name = new_name
        note.text = new_text
        self._update_edit_time()
        return note

    def change_task_status(self, note_data: int | str) -> None:
        note = self._get_note(note_data)

        if not isinstance(note, Task):
            raise NotATaskError(note_data)

        note.toggle()
        self._update_edit_time()

    @property
    def notes(self) -> tuple[tuple[int, str, str, str, None | bool], ...]:
        return tuple(
            (
                note.note_id,
                note.name,
                note.text,
                NoteType(type(note)).name,
                cast("Task", note).is_done
                if NoteType(type(note)).value is Task
                else None,
            )
            for note in self._notes.values()
        )

    def _update_edit_time(self) -> None:
        self._last_edited = datetime.now(UTC)

    def note(self, note_data: int | str) -> tuple[int, str, str, str, None | bool]:
        note = self._get_note(note_data)
        return (
            note.note_id,
            note.name,
            note.text,
            NoteType(type(note)).name,
            cast("Task", note).is_done if NoteType(type(note)).value is Task else None,
        )

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, new_name: str) -> None:
        if not new_name:
            raise NotebookEmptyNameError
        self._name = new_name
        self._update_edit_time()

    @property
    def last_edited(self) -> str:
        return self._last_edited.strftime("%d.%m.%Y %H:%M")

    def json(self) -> dict[int, NotebookJson]:
        data: dict[int, NotebookJson] = {
            self.notebook_id: {
                "name": self.name,
                "notes": {},
                "last_edited": self._last_edited.isoformat(),
                "next_id": self._next_id,
            },
        }

        notes_dict = data[self.notebook_id]["notes"]

        for note_id, note in self._notes.items():
            notes_dict[note_id] = note.json()[note_id]

        return data

    @classmethod
    def from_json(cls, notebook_json: NotebookJson, notebook_id: int = 0) -> Self:
        name = notebook_json["name"]
        last_edited = datetime.fromisoformat(notebook_json["last_edited"])
        next_id = notebook_json["next_id"]
        notes = notebook_json["notes"]

        notebook = cls(notebook_id, name, _last_edited=last_edited, _next_id=next_id)
        for note_key, note_json in notes.items():
            note_id = int(note_key)
            note = BaseNote.from_json(note_json, note_id)
            notebook._notes[note_id] = note
            notebook._names_index[note.name] = note

        return notebook
