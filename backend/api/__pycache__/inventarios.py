from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from backend.core.database import SessionLocal
from backend.core.models import Inventario, Producto, Sucursal

router = APIRouter(
    prefix="/inventarios",
    tags=["Inventarios"]
)


# Conexión con PostgreSQL
def obtener_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Estructura para registrar cantidades
class InventarioCrear(BaseModel):
    sucursal_id: int
    producto_id: int
    cantidad: int = Field(ge=0)


# Registrar inventario
@router.post("/")
def registrar_inventario(
    datos: InventarioCrear,
    db: Session = Depends(obtener_db)
):
    sucursal = db.query(Sucursal).filter(
        Sucursal.id == datos.sucursal_id
    ).first()

    if not sucursal:
        raise HTTPException(
            status_code=404,
            detail="Sucursal no encontrada"
        )

    producto = db.query(Producto).filter(
        Producto.id == datos.producto_id
    ).first()

    if not producto:
        raise HTTPException(
            status_code=404,
            detail="Producto no encontrado"
        )

    existente = db.query(Inventario).filter(
        Inventario.sucursal_id == datos.sucursal_id,
        Inventario.producto_id == datos.producto_id
    ).first()

    if existente:
        raise HTTPException(
            status_code=400,
            detail="El producto ya tiene inventario en esta sucursal"
        )

    inventario = Inventario(
        sucursal_id=datos.sucursal_id,
        producto_id=datos.producto_id,
        cantidad=datos.cantidad
    )

    db.add(inventario)
    db.commit()
    db.refresh(inventario)

    return {
        "mensaje": "Inventario registrado correctamente",
        "id": inventario.id,
        "sucursal_id": inventario.sucursal_id,
        "producto_id": inventario.producto_id,
        "cantidad": inventario.cantidad
    }


# Consultar todo el inventario
@router.get("/")
def listar_inventarios(db: Session = Depends(obtener_db)):
    registros = db.query(
        Inventario, Producto, Sucursal
    ).join(
        Producto, Inventario.producto_id == Producto.id
    ).join(
        Sucursal, Inventario.sucursal_id == Sucursal.id
    ).all()

    return [
        {
            "inventario_id": inventario.id,
            "sucursal": sucursal.nombre,
            "producto": producto.nombre,
            "sku": producto.sku,
            "cantidad": inventario.cantidad
        }
        for inventario, producto, sucursal in registros
    ]


# Consultar inventario de una sucursal
@router.get("/sucursal/{sucursal_id}")
def inventario_por_sucursal(
    sucursal_id: int,
    db: Session = Depends(obtener_db)
):
    sucursal = db.query(Sucursal).filter(
        Sucursal.id == sucursal_id
    ).first()

    if not sucursal:
        raise HTTPException(
            status_code=404,
            detail="Sucursal no encontrada"
        )

    registros = db.query(
        Inventario, Producto
    ).join(
        Producto, Inventario.producto_id == Producto.id
    ).filter(
        Inventario.sucursal_id == sucursal_id
    ).all()

    return [
        {
            "producto": producto.nombre,
            "sku": producto.sku,
            "cantidad": inventario.cantidad
        }
        for inventario, producto in registros
    ]