from sqlmodel import SQLModel, create_engine, Session

# Local sencillo con SQLite. Para usar Postgres cambia a:
# DATABASE_URL = "postgresql+psycopg://cocogum:PASS@db:5432/cocogum"
DATABASE_URL = "sqlite:///./fastapi.sqlite"
engine = create_engine(DATABASE_URL, echo=False)

def init_db():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session