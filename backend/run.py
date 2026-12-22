"""Entrypoint: initialize database and run the FastAPI server."""

import uvicorn
from app.database.session import initialize_database
from app.config import settings


def main():
    initialize_database()
    print("Database initialized.")
    uvicorn.run(
        "app.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=(settings.app_env == "development"),
    )


if __name__ == "__main__":
    main()
