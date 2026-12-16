from fastapi import FastAPI

app = FastAPI(title="F1 Pitwall AI", version="0.1.0")


@app.get("/")
def root():
    return {"message": "Welcome to F1 Pitwall AI 🏎️"}


@app.get("/health")
def health():
    return {"status": "ok"}
