from backend.core.local_database import crear_tablas_locales
from backend.core import models


if __name__ == "__main__":
    crear_tablas_locales()
    print("Base de datos local inicializada correctamente.")