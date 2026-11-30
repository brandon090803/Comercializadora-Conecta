from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.core.database import SessionLocal
from backend.core.models import Producto

from decimal import Decimal, InvalidOperation
from pydantic import BaseModel, Field

router = APIRouter(prefix="/productos", tags=["Productos"])


# Obtener conexión con PostgreSQL
def obtener_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Registrar producto
@router.post("/")
def crear_producto(
    sku: str,
    nombre: str,
    precio: float,
    descripcion: str = "",
    db: Session = Depends(obtener_db)
):
    existente = db.query(Producto).filter(
        Producto.sku == sku
    ).first()

    if existente:
        raise HTTPException(
            status_code=400,
            detail="El producto ya existe"
        )

    producto = Producto(
        sku=sku,
        nombre=nombre,
        precio=precio,
        descripcion=descripcion
    )

    db.add(producto)
    db.commit()
    db.refresh(producto)

    return {
        "mensaje": "Producto registrado correctamente",
        "producto": {
            "id": producto.id,
            "sku": producto.sku,
            "nombre": producto.nombre,
            "precio": float(producto.precio)
        }
    }


# Consultar todos los productos
@router.get("/")
def listar_productos(db: Session = Depends(obtener_db)):
    productos = db.query(Producto).all()

    return [
        {
            "id": p.id,
            "sku": p.sku,
            "nombre": p.nombre,
            "precio": float(p.precio),
            "activo": p.activo
        }
        for p in productos
    ]
    
    
    



class ProductoActualizar(BaseModel):
    nombre: str | None = None
    precio: Decimal | None = Field(default=None, ge=0)
    descripcion: str | None = None


@router.put("/{producto_id}")
def actualizar_producto(
    producto_id: int,
    datos: ProductoActualizar,
    db: Session = Depends(obtener_db)
):
    producto = db.query(Producto).filter(
        Producto.id == producto_id
    ).first()

    if not producto:
        raise HTTPException(
            status_code=404,
            detail="Producto no encontrado"
        )

    cambios = datos.model_dump(exclude_unset=True)

    for campo, valor in cambios.items():
        setattr(producto, campo, valor)

    db.commit()
    db.refresh(producto)

    return {
        "mensaje": "Producto actualizado correctamente",
        "id": producto.id,
        "sku": producto.sku,
        "nombre": producto.nombre,
        "precio": float(producto.precio),
        "descripcion": producto.descripcion
    }    