# NOVA — Personal Productivity Hub

A polished Flask + SQLite web app that brings your tasks, notes, spending and focus sessions into one place.

## Features
- Account registration and login (passwords are hashed)
- Personal dashboard with task and monthly spending summaries
- Tasks with categories, due dates, priorities and completion status
- Quick notes
- Expense tracker with monthly totals and category breakdown
- Built-in Pomodoro focus timer
- Responsive layout for desktop and mobile
- SQLite database created automatically

## Run on Windows 10/11

1. Install Python 3.10 or newer from https://www.python.org/downloads/.
   During installation, tick **Add Python to PATH**.
2. Extract the ZIP file to a folder, for example `C:\Users\YourName\Desktop\nova_productivity_hub`.
3. Open that folder in File Explorer.
4. Click the address bar, type `cmd`, and press Enter.
5. Create a virtual environment:

   ```bat
   py -m venv .venv
   ```

6. Activate it:

   ```bat
   .venv\Scripts\activate
   ```

7. Install Flask:

   ```bat
   py -m pip install -r requirements.txt
   ```

8. Start the website:

   ```bat
   py app.py
   ```

9. Open your browser and visit **http://127.0.0.1:5000**
10. Create an account and start using NOVA.

## Project structure

```text
nova_productivity_hub/
├── app.py
├── requirements.txt
├── README.md
├── nova.db                 # created automatically on first run
├── static/
│   ├── css/style.css
│   └── js/app.js
└── templates/
    ├── base.html
    ├── landing.html
    ├── auth.html
    ├── dashboard.html
    ├── tasks.html
    ├── notes.html
    ├── expenses.html
    └── focus.html
```

## Notes
- Your data is stored locally in `nova.db` in the project folder.
- To reset the app and erase all local data, stop the server and delete `nova.db`.
- This is a local development project. Before deploying publicly, set a strong random `SECRET_KEY`, turn off Flask debug mode, add CSRF protection and use a production WSGI server.
