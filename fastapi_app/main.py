from fastapi import FastAPI, Depends, HTTPException
from sqlmodel import Session, select
from .db import init_db, get_session
from .models import Item

app = FastAPI(title="FastAPI Service", version="0.1.0")

@app.on_event("startup")
def startup():
    init_db()

@app.get("/fastapi/health")
def health():
    return {"status": "ok"}

@app.post("/items", response_model=Item)
def create_item(item: Item, session: Session = Depends(get_session)):
    session.add(item)
    session.commit()
    session.refresh(item)
    return item

@app.get("/items/{item_id}", response_model=Item)
def get_item(item_id: int, session: Session = Depends(get_session)):
    obj = session.get(Item, item_id)
    if not obj:
        raise HTTPException(404, "Not found")
    return obj

@app.get("/items", response_model=list[Item])
def list_items(session: Session = Depends(get_session)):
    return session.exec(select(Item)).all()

@app.get("/")
def root():
    return {"message": "¡FastAPI está funcionando!"}

@app.get("/fastapi")
def fastapi_root():
    return {"message": "¡FastAPI está funcionando en /fastapi!"}