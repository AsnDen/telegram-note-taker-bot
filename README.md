# About

A Telegram bot for managing personal notes using notebooks.
Supports creating notebooks, adding, editing, viewing
and deleting notes via chat commands.

This project was created mainly for learning purposes and practicing
Python Telegram bot development, and file.
It is not intended for production use.

## How to run

### Requirements

- Python 3.14.3+

### Setup

1. Clone the repository
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Create `.env` file in the project root with the following content:

    ```env
    API_TOKEN=your_telegram_bot_token
    STORAGE_PATH="path_where_all_files_will_be_stored"
   ```

4. Run the bot

   ```bash
    python main.py
   ```

## Commands

- `/create <name>` — create a new notebook
- `/switch <name>` — select active notebook
- `/delete_notebook <name>` — delete notebook by its name
- `/view` — view all notes in active notebook
- `/list` — list all notebooks
- `/add` — start adding notes
- `/note <id>` — view a note
- `/edit <id>` — edit a note
- `/delete <id>` — delete a note
- `/check <id>` - (un)checks tasks

## Note types

There are 3 note types:

1. Note. General note type
2. Idea. Marked with `#idea` tag
3. Task. Has status: `todo` or `done`

## Data storage

All notes are stored locally in the `STORAGE_PATH` directory.
Each user has a separate folder identified by their Telegram user ID.

## License

This project is licensed under the MIT License.
