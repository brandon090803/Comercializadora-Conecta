from decimal import Decimal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.core.database import SessionLocal
from backend.core.models import (
    Venta,
    DetalleVenta,
    Inventario,
    Producto,
    Sucursal
)

router = APIRouter(prefix="/ventas", tags=["Ventas"])


def obtener_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Estructura de los productos incluidos en una venta
class ProductoVenta(BaseModel):
    producto_id: int
    cantidad: int = Field(gt=0)


# Estructura de una venta
class VentaCrear(BaseModel):
    sucursal_id: int
    productos: list[ProductoVenta]


# Registrar venta
@router.post("/")
def registrar_venta(
    datos: VentaCrear,
    db: Session = Depends(obtener_db)
):
    try:
        sucursal = db.query(Sucursal).filter(
            Sucursal.id == datos.sucursal_id,
            Sucursal.activa == True
        ).first()

        if not sucursal:
            raise HTTPException(
                status_code=404,
                detail="Sucursal no encontrada o inactiva"
            )

        if not datos.productos:
            raise HTTPException(
                status_code=400,
                detail="La venta debe incluir al menos un producto"
            )

        # Evitar productos repetidos en una misma solicitud
        ids = [p.producto_id for p in datos.productos]

        if len(ids) != len(set(ids)):
            raise HTTPException(
                status_code=400,
                detail="No repitas productos en la misma venta"
            )

        detalles = []
        total = Decimal("0.00")

        # Validar existencias antes de modificar inventario
        for item in datos.productos:

            inventario = db.query(Inventario).filter(
                Inventario.sucursal_id == datos.sucursal_id,
                Inventario.producto_id == item.producto_id
            ).with_for_update().first()

            if not inventario:
                raise HTTPException(
                    status_code=404,
                    detail=f"No existe inventario para el producto {item.producto_id}"
                )

            if inventario.cantidad < item.cantidad:
                raise HTTPException(
                    status_code=400,
                    detail=f"Stock insuficiente para el producto {item.producto_id}. Disponible: {inventario.cantidad}"
                )

            producto = db.query(Producto).filter(
                Producto.id == item.producto_id,
                Producto.activo == True
            ).first()

            if not producto:
                raise HTTPException(
                    status_code=404,
                    detail=f"Producto {item.producto_id} no encontrado o inactivo"
                )

            precio = Decimal(str(producto.precio))
            subtotal = precio * item.cantidad

            detalles.append({
                "inventario": inventario,
                "producto_id": producto.id,
                "cantidad": item.cantidad,
                "precio": precio,
                "subtotal": subtotal
            })

            total += subtotal

        # Crear registro general de la venta
        venta = Venta(
            codigo_operacion=str(uuid4()),
            sucursal_id=datos.sucursal_id,
            total=total,
            estado="completada"
        )

        db.add(venta)
        db.flush()

        # Registrar detalles y descontar existencias
        for detalle in detalles:

            inventario = detalle["inventario"]
            inventario.cantidad -= detalle["cantidad"]

            registro = DetalleVenta(
                venta_id=venta.id,
                producto_id=detalle["producto_id"],
                cantidad=detalle["cantidad"],
                precio_unitario=detalle["precio"],
                subtotal=detalle["subtotal"]
            )

            db.add(registro)

        db.commit()
        db.refresh(venta)

        return {
            "mensaje": "Venta registrada correctamente",
            "venta_id": venta.id,
            "codigo_operacion": venta.codigo_operacion,
            "sucursal_id": venta.sucursal_id,
            "total": float(venta.total),
            "estado": venta.estado
        }

    except Exception:
        db.rollback()
        raise
    
    
    
# ==========================================
# CONSULTAR HISTORIAL DE VENTAS
# ==========================================

@router.get("/")
def listar_ventas(db: Session = Depends(obtener_db)):

    ventas = db.query(Venta).order_by(
        Venta.fecha.desc()
    ).all()

    return [
        {
            "venta_id": venta.id,
            "codigo_operacion": venta.codigo_operacion,
            "sucursal_id": venta.sucursal_id,
            "total": float(venta.total),
            "estado": venta.estado,
            "fecha": venta.fecha
        }
        for venta in ventas
    ]



# CONSULTAR DETALLE DE UNA VENTA

@router.get("/{venta_id}")
def consultar_venta(
    venta_id: int,
    db: Session = Depends(obtener_db)
):

    venta = db.query(Venta).filter(
        Venta.id == venta_id
    ).first()

    if not venta:
        raise HTTPException(
            status_code=404,
            detail="Venta no encontrada"
        )

    detalles = db.query(DetalleVenta, Producto).join(
        Producto,
        DetalleVenta.producto_id == Producto.id
    ).filter(
        DetalleVenta.venta_id == venta_id
    ).all()

    return {
        "venta_id": venta.id,
        "codigo_operacion": venta.codigo_operacion,
        "sucursal_id": venta.sucursal_id,
        "total": float(venta.total),
        "estado": venta.estado,
        "fecha": venta.fecha,
        "productos": [
            {
                "producto_id": producto.id,
                "nombre": producto.nombre,
                "cantidad": detalle.cantidad,
                "precio_unitario": float(detalle.precio_unitario),
                "subtotal": float(detalle.subtotal)
            }
            for detalle, producto in detalles
        ]
    }    