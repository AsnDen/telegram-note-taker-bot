from abc import ABC
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from typing import Self, TypedDict, cast, override


class BaseNoteJson(TypedDict):
    type: str
    name: str
    text: str


class TaskJson(BaseNoteJson):
    is_done: bool


@dataclass
class BaseNote(ABC):
    note_id: int
    name: str
    text: str

    def json(self) -> Mapping[int, BaseNoteJson]:
        return {
            self.note_id: {
                "type": NoteType(type(self)).name,
                "name": self.name,
                "text": self.text,
            }
        }

    @classmethod
    def from_json(cls, note_json: BaseNoteJson, note_id: int = 0) -> Self:
        note_type = note_json["type"]
        name = note_json["name"]
        text = note_json["text"]
        return cast("Self", NoteType[note_type].create(note_id, name, text))


@dataclass
class Note(BaseNote):
    pass


@dataclass
class Task(BaseNote):
    is_done: bool = False

    def toggle(self) -> None:
        self.is_done = not self.is_done

    @override
    def json(self) -> Mapping[int, TaskJson]:
        return {
            self.note_id: {
                "type": NoteType(type(self)).name,
                "name": self.name,
                "text": self.text,
                "is_done": self.is_done,
            }
        }


@dataclass
class Idea(BaseNote):
    pass


class NoteType(Enum):
    NOTE = Note
    TASK = Task
    IDEA = Idea

    def create(
        self, note_id: int, name: str, text: str, *, task_status: None | bool = None
    ) -> BaseNote:
        note_type = self.value
        if note_type is Task and task_status is not None:
            return note_type(note_id, name, text, task_status)

        return note_type(note_id, name, text)
