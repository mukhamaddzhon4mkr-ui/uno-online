from sqlalchemy import create_engine, inspect, text 
from sqlalchemy.orm import DeclarativeBase

engine = create_engine("sqlite:///uno.db")

class Base(DeclarativeBase):
    pass

def create_tables():
    # создаёт таблицы по моделям, если их нет 
    Base.metadata.create_all(bind=engine)
    
    columns = []
    for column in inspect(engine).get_columns("users"):
        columns.append(column["name"])
        
    if "avatar" not in columns:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE users ADD COLUMN avatar TEXT"))

    if "nickname" not in columns:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE users ADD COLUMN nickname TEXT"))

    # у старых записей ника нет, показываем логин
    with engine.begin() as conn:
        conn.execute(text("UPDATE users SET nickname = username WHERE nickname IS NULL"))