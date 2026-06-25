# Game Tracker - Flask Web Application

A Flask-based web application for tracking your personal game collection. This application allows users to register, log in, browse games, add games to their collection, and track their gaming progress.

## Features

- User registration and authentication
- Browse a library of games with images from Wikipedia
- Add games to your personal collection
- Track played and completed status for each game
- Add notes to games in your collection
- Search functionality for finding specific games
- Responsive design for desktop and mobile

## Local Setup

1. Create a virtual environment (optional but recommended):
   ```bash
   python -m venv venv
   ```

2. Activate the virtual environment:
   - On Windows:
     ```bash
     venv\Scripts\activate
     ```
   - On macOS/Linux:
     ```bash
     source venv/bin/activate
     ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set up environment variables:
   - For Windows Command Prompt:
     ```
     set DATABASE_URL=sqlite:///game_tracker.db
     set SESSION_SECRET=your_secret_key_here
     ```
   - For Windows PowerShell:
     ```
     $env:DATABASE_URL="sqlite:///game_tracker.db"
     $env:SESSION_SECRET="your_secret_key_here"
     ```
   - For macOS/Linux:
     ```
     export DATABASE_URL=sqlite:///game_tracker.db
     export SESSION_SECRET=your_secret_key_here
     ```
   
   Note: For local development, you can use SQLite instead of PostgreSQL.

5. Database Setup:
   - If using SQLite locally, modify the `app.py` file:
   ```python
   # Replace this line:
   app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL")

   # With this code:
   db_uri = os.environ.get("DATABASE_URL", "sqlite:///game_tracker.db")
   # Handle PostgreSQL URI format from Heroku/Render
   if db_uri.startswith("postgres://"):
       db_uri = db_uri.replace("postgres://", "postgresql://", 1)
   app.config["SQLALCHEMY_DATABASE_URI"] = db_uri
   ```

6. Run the application:
   ```bash
   python main.py
   ```

7. Access the application in your browser at:
   ```
   http://localhost:5000
   ```

8. Initialize sample data:
   Once the app is running, visit:
   ```
   http://localhost:5000/init_sample_data
   ```

## Project Structure

```
game_tracker/
├── static/
│   ├── css/
│   │   └── custom.css
│   └── js/
│       └── main.js
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── games.html
│   ├── collection.html
│   ├── search.html
│   ├── profile.html
│   └── error.html
├── app.py
├── main.py
├── models.py
├── forms.py
├── routes.py
└── requirements.txt
```