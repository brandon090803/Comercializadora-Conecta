from fastapi import FastAPI
from sqlalchemy import text
from backend.core.database import engine
from backend.core.database import Base, engine
from backend.core import models
from backend.api.productos import router as productos_router
from backend.api.sucursales import router as sucursales_router
from backend.api.inventarios import router as inventarios_router
from backend.api.ventas import router as ventas_router
from backend.api.sincronizacion import router as sincronizacion_router



# Crear las tablas en PostgreSQL
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Comercializadora Conecta",
    description="Sistema de gestión de ventas e inventarios multisucursal",
    version="1.0.0"
)



app.include_router(productos_router)
app.include_router(sucursales_router)
app.include_router(inventarios_router)
app.include_router(ventas_router)
app.include_router(sincronizacion_router)




@app.get("/")
def inicio():
    return {
        "mensaje": "Sistema Comercializadora Conecta",
        "estado": "Servidor central funcionando",
        "version": "1.0.0"
    }


@app.get("/salud")
def verificar_salud():
    return {
        "estado": "OK",
        "servidor": "Central",
        "servicio": "Activo"
    }

@app.get("/db-check")
def verificar_base_datos():
    try:
        with engine.connect() as conexion:
            resultado = conexion.execute(text("SELECT 1"))
            return {
                "estado": "Conectado",
                "base_datos": "conecta_central",
                "respuesta": resultado.scalar()
            }
    except Exception as error:
        return {
            "estado": "Error de conexión",
            "detalle": str(error)
        }    


