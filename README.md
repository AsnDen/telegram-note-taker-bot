## About

A Telegram bot for managing personal notes using notebooks.
Supports creating notebooks, adding, editing, viewing, and deleting notes via chat commands.

This project was created mainly for learning purposes and practicing Python, Telegram bot development, and file
handling. It is not intended for production use.

## How to run

### Requirements

- Python 3.10+

### Setup

1. Clone the repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create `.env` file in the project root with the following content:
    ```
    API_TOKEN=your_telegram_bot_token
   ```
4. Run the bot
   ```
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

## Data storage

All notes are stored locally in the `notebooks/` directory.
Each user has a separate folder identified by their Telegram user ID.

## License

This project is licensed under the MIT License.
