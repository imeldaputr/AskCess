from fastapi import FastAPI

app = FastAPI(
    title="AskCess API",
    version="0.1.0",
)

@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "askcess-api",
    }