import contextlib
import html
from collections.abc import Generator
from typing import Any, cast

from telegram import Update
from telegram.ext import (
    Application,
    BaseHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from domain import (
    NotATaskError,
    Notebook,
    NotebookNotFoundError,
    NoteNotFoundError,
    NoteType,
    User,
)
from service import UserService

MAKE_NOTE_TYPE = 1
MAKE_NOTE_NAME = 2
MAKE_NOTE_TEXT = 3


def _initiaize_user(user_id: int, user_service: UserService) -> None:
    user: User = User(user_id)
    user_service.add_user(user)


def _split_text(text: str, limit: int = 4000) -> Generator[str]:
    return (text[i : i + limit] for i in range(0, len(text), limit))


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Sends users bot description."""
    if not update.effective_chat:
        return

    message = (
        "Hello, I'm note-taker bot",
        "I can make notebooks that allow you to save your notes.\n",
        "Use <code>/help</code> for command list",
    )

    _ = await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="".join(message),
        parse_mode="HTML",
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Sends user command list."""
    if not update.effective_chat:
        return

    commands = (
        ("/create <notebook_names>", "Creates notebooks with specific names"),
        ("/switch <notebook_name>", "Changes active notebook"),
        ("/delete <notebook_name>", "Deletes notebook"),
        (
            "/view <notes/tasks/ideas>",
            (
                "Shows all notes in a notebook."
                "If specified, shows only notes, tasks or ideas"
            ),
        ),
        ("/list", "Shows all notebooks"),
        ("/merge <notebook_1> <notebook_2> <new_notebook>", "Creates merged notebook"),
        ("/add", "Addition mode. Use /cancel to exit"),
        ("/edit <note_id>", "Edits note by id"),
        ("/note <note_id>", "Shows note by id"),
        ("/check <task_id>", "Changes task status"),
        ("/delete_note <note_id>", "Deletes note by id"),
    )

    lines = ["Command list:"]

    for command, desc in commands:
        lines.append(f"<code>{html.escape(command)}</code> {desc}")

    message = "\n".join(lines)

    _ = await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=message,
        parse_mode="HTML",
    )


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancel conversation handlers."""
    if not update.effective_chat:
        return ConversationHandler.END

    _ = await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Cancelled this mode.",
    )
    return ConversationHandler.END


async def create_notebook(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles creation of notebooks for each user.

    User can pass multiple notebook names.
    """
    if not (update.effective_user and update.effective_chat):
        return

    if not context.args:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter notebook names as command arguments.",
        )
        return

    user_service = cast("UserService", context.bot_data["user_service"])
    user_id = update.effective_user.id
    _initiaize_user(user_id, user_service)

    notebooks = context.args

    for notebook in notebooks:
        _ = user_service.create_notebook(user_id, notebook)

    _ = await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="New notebooks were created.",
    )


async def change_active_notebook(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handles changing active notebook."""
    if not (update.effective_user and update.effective_chat):
        return

    if not context.args:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter notebook name in the command.",
        )
        return

    user_service = cast("UserService", context.bot_data["user_service"])
    user_id = update.effective_user.id
    _initiaize_user(user_id, user_service)

    notebook_name = context.args[0]

    notebooks = user_service.get_user_notebooks(user_id)
    if notebook_name not in (notebook.name for notebook in notebooks):
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=f'Notebook "{notebook_name}" does not exist',
        )
        return

    user_service.change_selected_notebook(user_id, notebook_name)
    _ = await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=f'Notebook "{notebook_name}" is selected',
    )


async def merge_notebooks(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles merging notebooks."""
    if not (update.effective_user and update.effective_chat):
        return

    min_notebooks = 2
    if not context.args or len(set(context.args[:2])) < min_notebooks:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter 2 different notebook names.",
        )
        return

    user_service = cast("UserService", context.bot_data["user_service"])
    user_id = update.effective_user.id
    _initiaize_user(user_id, user_service)

    notebooks = context.args[:2]
    try:
        user_service.merge_notebooks(user_id, *notebooks)
    except NotebookNotFoundError:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="Notebook for merging must exist.",
        )
        return

    _ = await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Notebooks are merged successfully.",
    )


async def list_notebooks(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles viewing notebook list."""
    if not update.effective_user:
        return

    if not update.effective_chat:
        return

    user_service = cast("UserService", context.bot_data["user_service"])
    user_id = update.effective_user.id
    _initiaize_user(user_id, user_service)

    notebooks = user_service.get_user_notebooks(user_id)
    selected_notebook = user_service.get_user_selected_notebook(user_id)

    message = "Notebooks list:\n"
    message += "* - selected notebook\n"

    for notebook in notebooks:
        # Mark with selected notebook with *
        if notebook == selected_notebook:
            message += f"*{notebook.notebook_id}. {notebook.name}\n"
            continue
        message += f"{notebook.notebook_id}. {notebook.name}\n"

    _ = await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=message,
    )


async def view_notebook(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles viewing notebook."""
    if not (update.effective_user and update.effective_chat):
        return

    user_service = cast("UserService", context.bot_data["user_service"])
    user_id = update.effective_user.id
    _initiaize_user(user_id, user_service)

    notebook = user_service.get_user_selected_notebook(user_id)
    if notebook is None:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should select notebook first.",
        )
        return

    notes = user_service.get_user_notebook_content(user_id, notebook.notebook_id)
    last_edit_time = user_service.get_user_notebook_last_edit_time(
        user_id, notebook.notebook_id
    )

    note_type = None
    if context.args:
        note_type = context.args[0]

    if not notes:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="Notebook is empty.",
        )
        return

    note_types = {
        "tasks": "TASK",
        "ideas": "IDEA",
        "notes": "NOTE",
    }

    if note_type is None:
        pass
    elif note_type in ("tasks", "ideas", "notes"):
        notes = (note for note in notes if note[3] == note_types[note_type])
    else:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="Unknown argument.",
        )
        return

    message = _get_message_from_notes(*notes)
    message += f"Last edit: {last_edit_time}"

    split_message = _split_text(message)
    for part in split_message:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=part,
            parse_mode="HTML",
        )


async def view_note(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Gets note in notebook by its number."""
    if not (update.effective_user and update.effective_chat):
        return

    if not context.args:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter note number in the command.",
        )
        return

    user_service = cast("UserService", context.bot_data["user_service"])
    user_id = update.effective_user.id
    _initiaize_user(user_id, user_service)

    try:
        note_id = int(context.args[0])
    except ValueError:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter note number in the command.",
        )
        return

    notebook = user_service.get_user_selected_notebook(user_id)
    if notebook is None:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should select notebook first.",
        )
        return

    note = None
    try:
        note = user_service.get_user_selected_notebook_note(
            user_id, notebook.notebook_id, note_id
        )
    except NoteNotFoundError:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="Note number should be valid.",
        )
        return

    message = _get_message_from_notes(note)
    split_message = _split_text(message)
    for part in split_message:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=part,
            parse_mode="HTML",
        )


def _get_message_from_notes(
    *notes: tuple[int, str, str, str, None | bool],
) -> str:
    message = ""
    for note_id, name, text, note_type, task_status in notes:
        message += f"<u><b>{note_id}. {html.escape(name)}</b></u>\n"
        if note_type == "IDEA":
            message += "#idea\n"
        message += f"{html.escape(text)}\n"
        if note_type == "TASK":
            message += f"status: {'done' if task_status else 'todo'}\n"
        message += "\n"

    return message


async def check_task(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles task (un)checking."""
    if not (update.effective_user and update.effective_chat):
        return

    if not context.args:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter note number in the command.",
        )
        return

    user_service = cast("UserService", context.bot_data["user_service"])
    user_id = update.effective_user.id
    _initiaize_user(user_id, user_service)

    notebook = user_service.get_user_selected_notebook(user_id)
    if notebook is None:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should select notebook first.",
        )
        return

    try:
        note_id = int(context.args[0])
    except ValueError:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter note number in the command.",
        )
        return

    try:
        user_service.change_task_status(user_id, notebook.notebook_id, note_id)
    except NotATaskError:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter task id.",
        )
        return

    _ = await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Task status changed.",
    )


async def delete_notebook(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles deletion of notebook."""
    if not (update.effective_user and update.effective_chat):
        return

    if not context.args:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter notebook name in the command.",
        )
        return

    user_service = cast("UserService", context.bot_data["user_service"])
    user_id = update.effective_user.id
    _initiaize_user(user_id, user_service)

    notebook = context.args[0]

    try:
        _ = user_service.delete_notebook(user_id, notebook)
    except NotebookNotFoundError:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=f'Notebook "{notebook}" does not exist.',
        )
        return

    _ = await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=f'Notebook "{notebook}" is deleted.',
    )


async def delete_note(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles deleting note in a notebook."""
    if not (update.effective_user and update.effective_chat):
        return

    if not context.args:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter note number in the command.",
        )
        return

    user_service = cast("UserService", context.bot_data["user_service"])
    user_id = update.effective_user.id
    _initiaize_user(user_id, user_service)

    try:
        note_id = int(context.args[0])
    except ValueError:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter note number in the command.",
        )
        return

    notebook = user_service.get_user_selected_notebook(user_id)
    if notebook is None:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should select notebook first.",
        )
        return

    try:
        user_service.delete_note(user_id, notebook.notebook_id, note_id)
    except NoteNotFoundError:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="Note number should be valid.",
        )
        return

    _ = await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Note is deleted successfully",
    )


async def add_note(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handles adding note to a notebook."""
    if not (update.effective_user and update.effective_chat):
        return ConversationHandler.END

    user_service = cast("UserService", context.bot_data["user_service"])
    user_id = update.effective_user.id
    _initiaize_user(user_id, user_service)

    notebook = user_service.get_user_selected_notebook(user_id)

    if notebook is None:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="There is no selected notebook. Select notebook first.",
        )
        return ConversationHandler.END

    _ = await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=(
            "Send note status to make note.\n"
            "Use 1 to select note\n"
            "Use 2 o select idea\n"
            "Use 3 o select task\n"
            "Use <code>/cancel</code> command to stop taking notes."
        ),
        parse_mode="HTML",
    )
    return MAKE_NOTE_TYPE


async def edit_note(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handles editing note in a notebook."""
    if (
        not (update.effective_user and update.effective_chat)
        or context.user_data is None
    ):
        return ConversationHandler.END

    if not context.args:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter note number in the command.",
        )
        return ConversationHandler.END

    user_service = cast("UserService", context.bot_data["user_service"])
    user_id = update.effective_user.id
    _initiaize_user(user_id, user_service)

    notebook = user_service.get_user_selected_notebook(user_id)

    if notebook is None:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="There is no selected notebook. Select notebook first.",
        )
        return ConversationHandler.END

    try:
        note_id = int(context.args[0])
    except ValueError:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter note number in the command.",
        )
        return ConversationHandler.END

    context.user_data["note_id"] = note_id
    _ = await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Enter the new note name.",
    )

    return MAKE_NOTE_NAME


async def make_note_type(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Adds user notes to selected notebook."""
    if context.user_data is None:
        return ConversationHandler.END

    if not (update.effective_user and update.effective_chat and update.message):
        with contextlib.suppress(KeyError):
            del context.user_data["note_type"]
            del context.user_data["note_name"]
            del context.user_data["note_id"]
        return ConversationHandler.END

    note_types = {1: "NOTE", 2: "IDEA", 3: "TASK"}

    message = update.message.text
    if message is None:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter number from 1 to 3.",
        )
        return ConversationHandler.END

    try:
        num = int(message)
        if min(note_types) <= num <= max(note_types):
            context.user_data["note_type"] = NoteType[note_types[num]]
        else:
            _ = await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text="You should enter number of type.",
            )
            return ConversationHandler.END
    except ValueError:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter number of type.",
        )
        return ConversationHandler.END

    _ = await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Note type saved. Enter note name now.",
    )

    return MAKE_NOTE_NAME


async def make_note_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Adds user notes to the selected notebook."""
    if context.user_data is None:
        return ConversationHandler.END

    if not (update.effective_user and update.effective_chat and update.message):
        with contextlib.suppress(KeyError):
            del context.user_data["note_type"]
            del context.user_data["note_name"]
            del context.user_data["note_id"]
        return ConversationHandler.END

    context.user_data["note_name"] = update.message.text

    _ = await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Note name saved. Enter note text now.",
    )

    return MAKE_NOTE_TEXT


async def make_note_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Adds user notes to the selected notebook."""
    if context.user_data is None:
        return ConversationHandler.END

    if not (
        update.effective_user
        and update.effective_chat
        and update.message
        and update.message.text
    ):
        with contextlib.suppress(KeyError):
            del context.user_data["note_type"]
            del context.user_data["note_name"]
            del context.user_data["note_id"]
        return ConversationHandler.END

    user_service = cast("UserService", context.bot_data["user_service"])
    user_id = update.effective_user.id
    _initiaize_user(user_id, user_service)

    note_name = cast("str", context.user_data["note_name"])
    note_text = update.message.text
    notebook_id = cast(
        "Notebook", user_service.get_user_selected_notebook(user_id)
    ).notebook_id

    note_id = None
    with contextlib.suppress(KeyError):
        note_id = cast("int", context.user_data["note_id"])
    note_type = None
    with contextlib.suppress(KeyError):
        note_type = cast("NoteType", context.user_data["note_type"])

    if note_id is not None:
        user_service.change_note(user_id, notebook_id, note_id, note_name, note_text)
    elif note_type is not None:
        user_service.create_note(user_id, notebook_id, note_name, note_text, note_type)
    else:
        _ = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="Unknown error occured. Please, try later.",
        )
        return ConversationHandler.END

    with contextlib.suppress(KeyError):
        del context.user_data["note_type"]
        del context.user_data["note_name"]
        del context.user_data["note_id"]

    _ = await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Note is successfully saved.",
    )

    if note_id is None:
        return MAKE_NOTE_TYPE

    return ConversationHandler.END


def setup_handlers(application: Application[Any, Any, Any, Any, Any, Any]) -> None:  # pyright: ignore[reportExplicitAny]
    """Adds handlers to application."""
    cancel_handler: BaseHandler[Update, ContextTypes.DEFAULT_TYPE, object] = (
        CommandHandler("cancel", cancel)
    )
    make_note_handler = ConversationHandler(
        entry_points=[CommandHandler("add", add_note)],
        states={
            MAKE_NOTE_TYPE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, make_note_type)
            ],
            MAKE_NOTE_NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, make_note_name)
            ],
            MAKE_NOTE_TEXT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, make_note_text)
            ],
        },
        fallbacks=[cancel_handler],
    )
    change_note_handler = ConversationHandler(
        entry_points=[CommandHandler("edit", edit_note)],
        states={
            MAKE_NOTE_NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, make_note_name)
            ],
            MAKE_NOTE_TEXT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, make_note_text)
            ],
        },
        fallbacks=[cancel_handler],
    )
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))

    application.add_handler(CommandHandler("create", create_notebook))
    application.add_handler(CommandHandler("delete", delete_notebook))
    application.add_handler(CommandHandler("list", list_notebooks))
    application.add_handler(CommandHandler("switch", change_active_notebook))
    application.add_handler(CommandHandler("merge", merge_notebooks))

    application.add_handler(CommandHandler("view", view_notebook))

    application.add_handler(make_note_handler)
    application.add_handler(change_note_handler)
    application.add_handler(CommandHandler("note", view_note))
    application.add_handler(CommandHandler("check", check_task))
    application.add_handler(CommandHandler("delete_note", delete_note))
