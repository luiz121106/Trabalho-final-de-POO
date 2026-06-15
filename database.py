from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# IMPORTANTE: Troque 'root' pela sua senha do MySQL Workbench
# E troque 'nome_do_seu_banco' pelo schema que você criou lá
SQLALCHEMY_DATABASE_URL = "mysql+pymysql://root:Luiz1211.@localhost:3306/Alquimia_bar"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()