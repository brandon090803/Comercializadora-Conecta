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
    
    
    
# Estructura para actualizar existencias
class InventarioActualizar(BaseModel):
    cantidad: int = Field(ge=0)


# Actualizar inventario de un producto en una sucursal
@router.patch("/{sucursal_id}/{producto_id}")
def actualizar_inventario(
    sucursal_id: int,
    producto_id: int,
    datos: InventarioActualizar,
    db: Session = Depends(obtener_db)
):
    inventario = db.query(Inventario).filter(
        Inventario.sucursal_id == sucursal_id,
        Inventario.producto_id == producto_id
    ).first()

    if not inventario:
        raise HTTPException(
            status_code=404,
            detail="No existe inventario para este producto en esta sucursal"
        )

    inventario.cantidad = datos.cantidad

    db.commit()
    db.refresh(inventario)

    return {
        "mensaje": "Inventario actualizado correctamente",
        "sucursal_id": inventario.sucursal_id,
        "producto_id": inventario.producto_id,
        "nueva_cantidad": inventario.cantidad
    }    
    
    
    
# Registrar entrada de mercancía
@router.post("/entrada/{sucursal_id}/{producto_id}")
def ingresar_mercancia(
    sucursal_id: int,
    producto_id: int,
    datos: InventarioActualizar,
    db: Session = Depends(obtener_db)
):
    inventario = db.query(Inventario).filter(
        Inventario.sucursal_id == sucursal_id,
        Inventario.producto_id == producto_id
    ).first()

    if not inventario:
        raise HTTPException(
            status_code=404,
            detail="Inventario no encontrado"
        )

    if datos.cantidad <= 0:
        raise HTTPException(
            status_code=400,
            detail="La cantidad de entrada debe ser mayor que cero"
        )

    inventario.cantidad += datos.cantidad

    db.commit()
    db.refresh(inventario)

    return {
        "mensaje": "Mercancía ingresada correctamente",
        "sucursal_id": inventario.sucursal_id,
        "producto_id": inventario.producto_id,
        "unidades_ingresadas": datos.cantidad,
        "existencias_actuales": inventario.cantidad
    }    