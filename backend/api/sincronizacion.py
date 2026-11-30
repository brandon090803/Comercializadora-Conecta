from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from decimal import Decimal
from datetime import datetime
from typing import List
from uuid import UUID

from backend.core.database import SessionLocal
from backend.core import models


router = APIRouter(
    prefix="/sincronizacion",
    tags=["Sincronización"]
)


# Conexión a la base de datos central
def obtener_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Estructura de cada producto de la venta
class DetalleVentaSync(BaseModel):
    producto_id: int
    cantidad: int = Field(gt=0)
    precio_unitario: Decimal = Field(ge=0)


# Estructura de la venta enviada por la sucursal
class VentaSync(BaseModel):
    codigo_operacion: UUID
    sucursal_id: int
    detalles: List[DetalleVentaSync]
    fecha: datetime | None = None


# ESTRUCTURA PARA SINCRONIZAR ENTRADAS
class EntradaMercanciaSync(BaseModel):
    codigo_operacion: UUID
    sucursal_id: int

    sku: str
    cantidad: int = Field(gt=0)

    # Datos opcionales para registrar un producto nuevo
    nombre: str | None = None
    descripcion: str | None = None
    precio: Decimal | None = Field(default=None, ge=0)

    fecha: datetime | None = None
    

# Endpoint para recibir ventas de las sucursales
@router.post("/ventas")
def recibir_venta(
    venta: VentaSync,
    db: Session = Depends(obtener_db)
):

    codigo = str(venta.codigo_operacion)

    # 1. Comprobar si la venta ya fue recibida
    venta_existente = db.query(models.Venta).filter(
        models.Venta.codigo_operacion == codigo
    ).first()

    if venta_existente:
        return {
            "mensaje": "Esta venta ya había sido recibida.",
            "codigo_operacion": codigo,
            "estado": "ya_recibida"
        }

    try:
        # 2. Verificar que exista la sucursal
        sucursal = db.query(models.Sucursal).filter(
            models.Sucursal.id == venta.sucursal_id
        ).first()

        if not sucursal:
            raise HTTPException(
                status_code=404,
                detail="La sucursal no existe."
            )

        total = Decimal("0")
        detalles_registrados = []

        # 3. Validar productos y existencias
        for detalle in venta.detalles:

            inventario = db.query(models.Inventario).filter(
                models.Inventario.sucursal_id == venta.sucursal_id,
                models.Inventario.producto_id == detalle.producto_id
            ).with_for_update().first()

            if not inventario:
                raise HTTPException(
                    status_code=404,
                    detail=f"No existe inventario para el producto {detalle.producto_id}."
                )

            if inventario.cantidad < detalle.cantidad:
                raise HTTPException(
                    status_code=409,
                    detail=f"Inventario insuficiente para el producto {detalle.producto_id}."
                )

            subtotal = detalle.precio_unitario * detalle.cantidad
            total += subtotal

            detalles_registrados.append({
                "producto_id": detalle.producto_id,
                "cantidad": detalle.cantidad,
                "precio_unitario": detalle.precio_unitario,
                "subtotal": subtotal,
                "inventario": inventario
            })

        # 4. Crear la venta en la base central
        nueva_venta = models.Venta(
            codigo_operacion=codigo,
            sucursal_id=venta.sucursal_id,
            total=total,
            estado="completada",
            fecha=venta.fecha or datetime.now()
        )

        db.add(nueva_venta)
        db.flush()

        # 5. Registrar detalles y descontar inventario central
        for detalle in detalles_registrados:

            nuevo_detalle = models.DetalleVenta(
                venta_id=nueva_venta.id,
                producto_id=detalle["producto_id"],
                cantidad=detalle["cantidad"],
                precio_unitario=detalle["precio_unitario"],
                subtotal=detalle["subtotal"]
            )

            detalle["inventario"].cantidad -= detalle["cantidad"]

            db.add(nuevo_detalle)

        # 6. Confirmar la transacción
        db.commit()

        return {
            "mensaje": "Venta sincronizada correctamente.",
            "codigo_operacion": codigo,
            "venta_id": nueva_venta.id,
            "total": str(total),
            "estado": "sincronizada"
        }

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()

        # Si otra solicitud registró la misma venta simultáneamente
        venta_existente = db.query(models.Venta).filter(
            models.Venta.codigo_operacion == codigo
        ).first()

        if venta_existente:
            return {
                "mensaje": "Esta venta ya había sido recibida.",
                "codigo_operacion": codigo,
                "estado": "ya_recibida"
            }

        raise HTTPException(
            status_code=409,
            detail="No fue posible registrar la venta por un conflicto de integridad."
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Ocurrió un error al recibir la venta."
        )
        
        
# ==========================================
# ENDPOINT PARA RECIBIR ENTRADAS DE MERCANCÍA
# ==========================================

@router.post("/entradas")
def recibir_entrada(
    entrada: EntradaMercanciaSync,
    db: Session = Depends(obtener_db)
):

    codigo = str(entrada.codigo_operacion)

    try:

        # 1. Verificar si la operación ya fue recibida
        entrada_existente = db.query(
            models.EntradaMercancia
        ).filter(
            models.EntradaMercancia.codigo_operacion == codigo
        ).first()

        if entrada_existente:
            return {
                "mensaje": "Esta entrada ya había sido recibida.",
                "codigo_operacion": codigo,
                "estado": "ya_recibida"
            }

        # 2. Verificar que exista la sucursal
        sucursal = db.query(models.Sucursal).filter(
            models.Sucursal.id == entrada.sucursal_id
        ).first()

        if not sucursal:
            raise HTTPException(
                status_code=404,
                detail="La sucursal no existe."
            )

        # 3. Buscar el producto mediante su SKU
        producto = db.query(models.Producto).filter(
            models.Producto.sku == entrada.sku
        ).first()

        # 4. Si el producto no existe, crearlo
        if not producto:

            if not entrada.nombre or entrada.precio is None:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "Para registrar un producto nuevo "
                        "se requiere nombre y precio."
                    )
                )

            producto = models.Producto(
                sku=entrada.sku,
                nombre=entrada.nombre,
                descripcion=entrada.descripcion,
                precio=entrada.precio,
                activo=True
            )

            db.add(producto)
            db.flush()

        # 5. Buscar el inventario de ese producto en la sucursal
        inventario = db.query(models.Inventario).filter(
            models.Inventario.sucursal_id == entrada.sucursal_id,
            models.Inventario.producto_id == producto.id
        ).with_for_update().first()

        # 6. Crear o actualizar las existencias
        if inventario:

            inventario.cantidad += entrada.cantidad

        else:

            inventario = models.Inventario(
                sucursal_id=entrada.sucursal_id,
                producto_id=producto.id,
                cantidad=entrada.cantidad
            )

            db.add(inventario)

        # 7. Registrar la operación de entrada
        nueva_entrada = models.EntradaMercancia(
            codigo_operacion=codigo,
            sucursal_id=entrada.sucursal_id,
            producto_id=producto.id,
            cantidad=entrada.cantidad,
            estado="sincronizada"
        )

        db.add(nueva_entrada)

        # 8. Confirmar todos los cambios
        db.commit()

        return {
            "mensaje": "Entrada de mercancía sincronizada correctamente.",
            "codigo_operacion": codigo,
            "producto": producto.nombre,
            "sku": producto.sku,
            "cantidad_ingresada": entrada.cantidad,
            "inventario_actual": inventario.cantidad,
            "estado": "sincronizada"
        }

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:

        db.rollback()

        # Comprobar si otra solicitud registró la misma operación
        entrada_existente = db.query(
            models.EntradaMercancia
        ).filter(
            models.EntradaMercancia.codigo_operacion == codigo
        ).first()

        if entrada_existente:
            return {
                "mensaje": "Esta entrada ya había sido recibida.",
                "codigo_operacion": codigo,
                "estado": "ya_recibida"
            }

        raise HTTPException(
            status_code=409,
            detail="Conflicto de integridad al registrar la entrada."
        )

    except Exception:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Ocurrió un error al recibir la entrada de mercancía."
        )        