from fastapi import FastAPI

app = FastAPI(title="Cafe System API")

@app.get("/")
def raiz():
    return {
        "nome": "Cafe System API",
        "documentacao": "/docs",
        "saude": "/health",
    }

@app.get("/health")
def health():
    return {"status": "ok"}