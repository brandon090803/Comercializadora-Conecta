import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker

from backend.core.database import Base

# Cargar configuración
BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

# Obtener credenciales locales
DB_HOST = os.getenv("LOCAL_DB_HOST")
DB_PORT = os.getenv("LOCAL_DB_PORT")
DB_NAME = os.getenv("LOCAL_DB_NAME")
DB_USER = os.getenv("LOCAL_DB_USER")
DB_PASSWORD = os.getenv("LOCAL_DB_PASSWORD")

if not all([DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD]):
    raise ValueError("Faltan variables de conexión local en .env")

# Construir conexión
LOCAL_DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=int(DB_PORT),
    database=DB_NAME
)

# Motor de conexión local
local_engine = create_engine(
    LOCAL_DATABASE_URL,
    pool_pre_ping=True
)

# Sesiones locales
LocalSession = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=local_engine
)


# Crear las tablas en la base de datos local
def crear_tablas_locales():
    Base.metadata.create_all(bind=local_engine)