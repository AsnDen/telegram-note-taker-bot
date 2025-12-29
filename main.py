import html
import logging
import os
from pathlib import Path

import dotenv
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    ContextTypes,
    CommandHandler,
    MessageHandler,
    filters,
    ConversationHandler,
)

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)

NOTE_SEPARATOR = "<!-- NOTE -->\n"
# Used in conversation handlers
MAKE_NEW_NOTE = 1
CHANGE_OLD_NOTE = 2

# ============================================
#         Commands logic starts here
# ============================================


# ==========================
# Path section


def get_user_path(user_id: int) -> Path:
    """Returns path to user's folder"""
    return Path(f"notebooks/{user_id}")


def get_user_config_path(user_id: int) -> Path:
    """Returns path to user's config file"""
    return get_user_path(user_id) / "config.txt"


def get_selected_notebook_path(user_id: int) -> Path:
    """Returns path to user's selected notebook"""
    return get_user_path(user_id) / f"{get_selected_notebook_name(user_id)}.md"


# ==========================
# Validation section


def ensure_user_initialized(user_id: int) -> None:
    """Creates required folders and files for user"""
    notebooks_path = get_user_path(user_id)
    notebooks_path.mkdir(parents=True, exist_ok=True)
    config_path = get_user_config_path(user_id)
    config_path.touch(exist_ok=True)


def is_notebook_created(user_id: int, notebook: str) -> bool:
    return notebook in get_all_notebooks(user_id)


def is_active_notebook_created(user_id: int) -> bool:
    selected_notebook = get_selected_notebook_name(user_id)
    return is_notebook_created(user_id, selected_notebook)


def is_active_notebook_selected(user_id: int) -> bool:
    selected_notebook = get_selected_notebook_name(user_id)
    # If config file is empty, then selected_notebook = ""
    return bool(selected_notebook.strip())


def is_active_notebook_available(user_id: int):
    return is_active_notebook_selected(user_id) and is_active_notebook_created(user_id)


def is_note_available(user_id: int, note_id: int) -> bool:
    if note_id < 1:
        return False

    path = get_selected_notebook_path(user_id)
    with open(path, encoding="utf-8") as file:
        content = file.read()

    note_quantity = content.count(NOTE_SEPARATOR)

    return note_id <= note_quantity


# ==========================
# Notebooks section


def get_all_notebooks(user_id: int) -> tuple[str, ...]:
    """Returns list of all notebooks that were created by user"""
    notebooks_path = get_user_path(user_id)
    note_files = notebooks_path.glob("*.md")
    return tuple(map(lambda obj: obj.name.removesuffix(".md"), note_files))


def get_selected_notebook_name(user_id: int) -> str:
    """Returns user's selected notebook name"""
    path = get_user_config_path(user_id)
    with open(path, encoding="utf-8") as file:
        return file.readline().strip()


def select_notebook(user_id: int, notebook: str) -> None:
    """Selects new notebook as active"""
    path = get_user_config_path(user_id)
    with open(path, "w", encoding="utf-8") as file:
        file.write(notebook)


def create_notebook(notebook_path: Path) -> None:
    """Creates single notebook"""
    notebook_path.touch(exist_ok=True)


def create_notebooks(user_id: int, notebooks: list[str]) -> None:
    """Creates multiple notebooks"""
    notebooks_path = get_user_path(user_id)
    for notebook_name in notebooks:
        file_path = notebooks_path / f"{notebook_name}.md"
        create_notebook(file_path)


def delete_notebook(user_id: int, notebook: str) -> None:
    """Deletes notebook"""
    notebook_path = get_user_path(user_id) / f"{notebook}.md"
    notebook_path.unlink(missing_ok=True)


def get_notebook_content(user_id: int) -> str:
    """Returns numeric notebook content"""
    path = get_selected_notebook_path(user_id)
    message = ""
    with open(path, encoding="utf-8") as file:
        content = file.read()

    notes = content.split(NOTE_SEPARATOR)
    for note_id, note in enumerate(notes):
        # skip first empty line
        if note_id == 0:
            continue
        message += f"{note_id}. {note}\n"

    return message


def merge_notebooks(user_id: int, notebook_1: str, notebook_2: str, new_notebook: str) -> None:
    """Merges content from 2 different notebooks into 1"""
    path = get_user_path(user_id)
    with (
        open(path / f"{notebook_1}.md", encoding="utf-8") as file_1,
        open(path / f"{notebook_2}.md", encoding="utf-8") as file_2,
    ):
        content = file_1.readlines() + ["\n"] + file_2.readlines()
    with open(path / f"{new_notebook}.md", "w", encoding="utf-8") as new_file:
        new_file.writelines(content)


# ==========================
# Notes section


def make_note(user_id: int, message: str) -> None:
    """Make single note in notebook"""
    path = get_selected_notebook_path(user_id)
    with open(path, "a", encoding="utf-8") as file:
        file.write(NOTE_SEPARATOR)
        file.writelines(message + "\n")


def view_note(user_id: int, note_id: int) -> str:
    """Gets note in notebook by its number"""
    path = get_selected_notebook_path(user_id)
    with open(path, encoding="utf-8") as file:
        content = file.read()

    notes = content.split(NOTE_SEPARATOR)
    return notes[note_id]


def edit_note(user_id: int, note_id: int, new_note: str) -> None:
    """Changes note text by its id"""
    path = get_selected_notebook_path(user_id)
    with open(path, encoding="utf-8") as file:
        content = file.read()

    notes = content.split(NOTE_SEPARATOR)
    notes[note_id] = new_note + "\n"
    with open(path, "w", encoding="utf-8") as file:
        file.write(NOTE_SEPARATOR.join(notes))


def delete_note(user_id: int, note_id: int) -> None:
    """Deletes note by its id"""
    path = get_selected_notebook_path(user_id)
    with open(path, encoding="utf-8") as file:
        content = file.read()
    notes = content.split(NOTE_SEPARATOR)
    notes.pop(note_id)
    new_content = NOTE_SEPARATOR.join(notes)
    with open(path, "w", encoding="utf-8") as file:
        file.write(new_content)


# ============================================
#         Bot commands start here
# ============================================


# ==========================
# Validation


async def is_active_notebook_valid(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    user_id = update.effective_user.id

    if not is_active_notebook_available(user_id):
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You must select existing notebook as active for this command.",
        )
        return False

    return True


async def is_note_valid(update: Update, context: ContextTypes.DEFAULT_TYPE, note_id: int) -> bool:
    user_id = update.effective_user.id

    if not is_note_available(user_id, note_id):
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You must enter existing note id for this command.",
        )
        return False

    return True


# ==========================
# Commands


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Sends users bot description"""
    user_id = update.effective_user.id
    ensure_user_initialized(user_id)

    message = """
    Hello, I'm note-taker bot. I can make notebooks that allow you to save your notes.
    Use <code>/help</code> for command list
    """

    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=message,
        parse_mode="HTML",
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Sends user command list"""
    commands = [
        ("/create <notebook_names>", "Creates notebooks with specific names"),
        ("/switch <notebook_name>", "Changes active notebook"),
        ("/delete_notebook <notebook_name>", "Deletes notebook"),
        ("/view", "Shows all notes in a notebook"),
        ("/list", "Shows all notebooks"),
        ("/merge <notebook_1> <notebook_2> <new_notebook>", "Creates merged notebook"),
        ("/add", "Addition mode. Use /cancel to exit"),
        ("/edit <note_id>", "Edits note by id"),
        ("/note <note_id>", "Shows note by id"),
        ("/delete <note_id>", "Deletes note by id"),
    ]

    lines = ["Command list:"]

    for command, desc in commands:
        lines.append(f"<code>{html.escape(command)}</code> {desc}")

    message = "\n".join(lines)

    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=message,
        parse_mode="HTML",
    )


async def create_notebook_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles creation of notebooks for each user. User can pass multiple notebook names"""
    user_id = update.effective_user.id
    ensure_user_initialized(user_id)

    if not context.args:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter notebook names as command arguments.",
        )
        return

    notebooks = context.args
    create_notebooks(user_id, notebooks)
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="New notebooks were created.",
    )


async def change_active_notebook_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles changing active notebook"""
    user_id = update.effective_user.id
    ensure_user_initialized(user_id)

    try:
        notebook = context.args[0]
    except IndexError:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter notebook name in the command.",
        )
        return

    if not is_notebook_created(user_id, notebook):
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=f'Notebook "{notebook}" does not exist',
        )
        return

    select_notebook(user_id, notebook)
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=f'Notebook "{notebook}" is selected',
    )


async def delete_notebook_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles deletion of notebook"""
    user_id = update.effective_user.id
    ensure_user_initialized(user_id)

    try:
        notebook = context.args[0]
    except IndexError:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter notebook name in the command.",
        )
        return

    if not is_notebook_created(user_id, notebook):
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=f'Notebook "{notebook}" does not exist.',
        )
        return

    delete_notebook(user_id, notebook)
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=f'Notebook "{notebook}" is deleted.',
    )


async def view_notebook_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles viewing notebook"""
    user_id = update.effective_user.id
    ensure_user_initialized(user_id)

    if not await is_active_notebook_valid(update, context):
        return

    message = get_notebook_content(user_id)

    if not message:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=f"Notebook is empty.",
        )
        return

    await context.bot.send_message(chat_id=update.effective_chat.id, text=message)


async def list_notebooks_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles viewing notebook list"""
    user_id = update.effective_user.id
    ensure_user_initialized(user_id)

    notebooks = get_all_notebooks(user_id)
    selected_notebook = get_selected_notebook_name(user_id)
    message = "Notebooks list:\n"
    message += "* - selected notebook\n"

    # We remove .md from notebook name here
    for notebook in notebooks:
        if notebook == selected_notebook:
            # Mark with selected notebook with *
            message += f"*{notebook}\n"
            continue
        message += f"{notebook}\n"

    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=message,
    )


async def merge_notebooks_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles merging notebooks"""
    user_id = update.effective_user.id
    ensure_user_initialized(user_id)

    if not context.args:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter 3 different notebook names.",
        )
        return

    files = context.args[:3]
    if len(set(files)) < 3:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter 3 different notebook names.",
        )
        return

    if (not is_notebook_created(user_id, files[0])) or (not is_notebook_created(user_id, files[1])):
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="Files for merging must exist.",
        )
        return

    if is_notebook_created(user_id, files[2]):
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="File to be merged into must not exist.",
        )
        return

    merge_notebooks(user_id, *files)
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Notebooks are merged successfully.",
    )


async def add_note_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handles adding note to a notebook"""
    user_id = update.effective_user.id
    ensure_user_initialized(user_id)

    if not await is_active_notebook_valid(update, context):
        return ConversationHandler.END

    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Send messages to make notes. Use <code>/cancel</code> command to stop taking notes.",
        parse_mode="HTML",
    )
    return MAKE_NEW_NOTE


async def make_note_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Adds user notes to the selected notebook"""
    user_id = update.effective_user.id
    note = update.message.text
    make_note(user_id, note)

    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Note is successfully saved.",
    )

    return MAKE_NEW_NOTE


async def view_note_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Gets note in notebook by its number"""
    user_id = update.effective_user.id
    ensure_user_initialized(user_id)

    try:
        note_id = int(context.args[0])
    except ValueError:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You must enter the note number.",
        )
        return
    except IndexError:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter note number in the command.",
        )
        return

    if not await is_active_notebook_valid(update, context):
        return

    if not await is_note_valid(update, context, note_id):
        return

    note = view_note(user_id, note_id)

    await context.bot.send_message(chat_id=update.effective_chat.id, text=note)


async def edit_note_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handles editing note in a notebook"""
    user_id = update.effective_user.id
    ensure_user_initialized(user_id)

    try:
        note_id = int(context.args[0])
    except ValueError:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You must enter the note number.",
        )
        return ConversationHandler.END
    except IndexError:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter note number in the command.",
        )
        return ConversationHandler.END

    if not await is_active_notebook_valid(update, context):
        return ConversationHandler.END

    if not await is_note_valid(update, context, note_id):
        return ConversationHandler.END

    context.user_data["edited_note_id"] = note_id
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Enter the new note text.",
    )
    return CHANGE_OLD_NOTE


async def get_new_note_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handles seeing note in a notebook"""
    user_id = update.effective_user.id

    note_id = context.user_data.get("edited_note_id")
    new_text = update.message.text

    edit_note(user_id, note_id, new_text)
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Text was replaced.",
    )

    context.user_data.pop("edited_note_id", None)
    return ConversationHandler.END


async def delete_note_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles deleting note in a notebook"""
    user_id = update.effective_user.id
    ensure_user_initialized(user_id)

    try:
        note_id = int(context.args[0])
    except ValueError:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You must enter the note number.",
        )
        return
    except IndexError:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="You should enter note number in the command.",
        )
        return

    if not await is_active_notebook_valid(update, context):
        return

    if not await is_note_valid(update, context, note_id):
        return

    delete_note(user_id, note_id)

    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Note is deleted successfully",
    )


async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Used to cancel Conversation handlers"""
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Cancelled this mode.",
    )
    return ConversationHandler.END


if __name__ == "__main__":
    dotenv.load_dotenv()
    TOKEN = os.getenv("API_TOKEN")

    if not TOKEN:
        raise RuntimeError("API_TOKEN is not set")

    application = ApplicationBuilder().token(TOKEN).build()

    start_handler = CommandHandler("start", start_command)
    help_handler = CommandHandler("help", help_command)
    cancel_handler = CommandHandler("cancel", cancel_command)

    create_notebook_handler = CommandHandler("create", create_notebook_command)
    change_notebook_handler = CommandHandler("switch", change_active_notebook_command)
    delete_notebook_handler = CommandHandler("delete_notebook", delete_notebook_command)
    view_notebook_handler = CommandHandler("view", view_notebook_command)
    list_notebooks_handler = CommandHandler("list", list_notebooks_command)
    merge_notebooks_handler = CommandHandler("merge", merge_notebooks_command)

    make_note_handler = ConversationHandler(
        entry_points=[CommandHandler("add", add_note_command)],
        states={MAKE_NEW_NOTE: [MessageHandler(filters.TEXT & ~filters.COMMAND, make_note_command)]},
        fallbacks=[cancel_handler],
    )
    edit_note_handler = ConversationHandler(
        entry_points=[CommandHandler("edit", edit_note_command)],
        states={CHANGE_OLD_NOTE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_new_note_command)]},
        fallbacks=[cancel_handler],
    )
    view_note_handler = CommandHandler("note", view_note_command)
    delete_note_handler = CommandHandler("delete", delete_note_command)

    application.add_handler(start_handler)
    application.add_handler(help_handler)

    application.add_handler(create_notebook_handler)
    application.add_handler(change_notebook_handler)
    application.add_handler(delete_notebook_handler)
    application.add_handler(view_notebook_handler)
    application.add_handler(list_notebooks_handler)
    application.add_handler(merge_notebooks_handler)

    application.add_handler(make_note_handler)
    application.add_handler(edit_note_handler)
    application.add_handler(view_note_handler)
    application.add_handler(delete_note_handler)

    application.run_polling()
