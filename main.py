from fastapi import FastAPI
from api.upload import router as upload_router
from api.chat import router as chat_router
from api.document import router as document_router
from api.auth import router as auth_router
from api.organization import router as organization_router

app = FastAPI()


@app.get("/")
async def root():
    return {
        "message": "Rag Api"
    }


app.include_router(upload_router)
app.include_router(chat_router)
app.include_router(document_router)
app.include_router(auth_router)
app.include_router(organization_router)