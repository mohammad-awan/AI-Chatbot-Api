from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from datetime import date

from app.routes import auth, chat, pages

app = FastAPI(
    title="AI Chatbot API",
    description="Backend API with JWT authentication, PostgreSQL chat history, and AI chat.",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(pages.router)
app.include_router(auth.router)
app.include_router(chat.router)


@app.get("/")
def health_check():
    today = date.today()
    return {
        "Health": "Ok",
        "Date": today
    }