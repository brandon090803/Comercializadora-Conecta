from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.core.local_database import LocalSession
from backend.core.models import Producto, Inventario, Sucursal

from backend.core import models

from decimal import Decimal
from uuid import uuid4
from pydantic import BaseModel, Field
from backend.core.models import Venta, DetalleVenta

from fastapi.middleware.cors import CORSMiddleware

from backend.sucursales.sincronizador import sincronizar_todo


class ProductoVenta(BaseModel):
    producto_id: int
    cantidad: int = Field(gt=0)


class VentaCrear(BaseModel):
    sucursal_id: int
    productos: list[ProductoVenta]
    
    
class InventarioActualizar(BaseModel):
    cantidad: int = Field(ge=0)
    

# ESTRUCTURA PARA ENTRADAS DE MERCANCÍA
class EntradaMercanciaCrear(BaseModel):
    sucursal_id: int

    sku: str = Field(min_length=1)
    cantidad: int = Field(gt=0)

    nombre: str | None = None
    descripcion: str | None = None
    precio: Decimal | None = Field(default=None, ge=0)
            

app = FastAPI(
    title="Comercializadora Conecta - Sucursal 1",
    description="Sistema local de ventas e inventarios",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500", "http://127.0.0.1:5500"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Conexión con la base de datos local
def obtener_db():
    db = LocalSession()
    try:
        yield db
    finally:
        db.close()
        
        
@app.patch("/ventas/{venta_id}/sincronizada")
def marcar_venta_sincronizada(venta_id: int):

    db = LocalSession()

    try:
        venta = db.query(models.Venta).filter(
            models.Venta.id == venta_id
        ).first()

        if not venta:
            raise HTTPException(
                status_code=404,
                detail="Venta no encontrada."
            )

        if venta.estado == "sincronizada":
            return {
                "mensaje": "La venta ya estaba sincronizada.",
                "estado": venta.estado
            }

        if venta.estado != "pendiente_sincronizacion":
            raise HTTPException(
                status_code=409,
                detail="La venta no está pendiente de sincronización."
            )

        venta.estado = "sincronizada"

        db.commit()

        return {
            "mensaje": "Venta marcada como sincronizada correctamente.",
            "venta_id": venta.id,
            "codigo_operacion": venta.codigo_operacion,
            "estado": venta.estado
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="No fue posible actualizar el estado de la venta."
        )

    finally:
        db.close()
        
                


# Página principal
@app.get("/")
def inicio():
    return {
        "mensaje": "Servidor de Sucursal 1",
        "estado": "Funcionando",
        "base_datos": "conecta_sucursal_1"
    }


# Verificar conexión local
@app.get("/salud")
def verificar_salud(db: Session = Depends(obtener_db)):
    try:
        db.query(Sucursal).limit(1).all()

        return {
            "estado": "OK",
            "servidor": "Sucursal 1",
            "base_datos": "conecta_sucursal_1"
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="No fue posible consultar la base de datos local"
        )



# COMPROBAR CONEXIÓN CON SERVIDOR CENTRAL

@app.get("/salud/central")
def comprobar_conexion_central():

    import httpx

    try:

        respuesta = httpx.get(
            "http://127.0.0.1:8000/openapi.json",
            timeout=3.0
        )

        respuesta.raise_for_status()

        return {
            "estado": "conectado",
            "mensaje": "Servidor central disponible"
        }

    except httpx.RequestError:

        return {
            "estado": "desconectado",
            "mensaje": "Servidor central no disponible"
        }

    except httpx.HTTPStatusError:

        return {
            "estado": "desconectado",
            "mensaje": "Servidor central respondió con un error"
        }
        
        

# Consultar productos locales
@app.get("/productos/")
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


# Consultar inventario local
@app.get("/inventarios/")
def listar_inventarios(db: Session = Depends(obtener_db)):

    registros = db.query(
        Inventario, Producto
    ).join(
        Producto,
        Inventario.producto_id == Producto.id
    ).all()

    return [
        {
            "producto_id": producto.id,
            "producto": producto.nombre,
            "cantidad": inventario.cantidad
        }
        for inventario, producto in registros
    ]
    
    

# Actualizar inventario local
@app.patch("/inventarios/{sucursal_id}/{producto_id}")
def actualizar_inventario_local(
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
            detail="Registro de inventario no encontrado."
        )

    inventario.cantidad = datos.cantidad

    db.commit()

    return {
        "mensaje": "Inventario local actualizado correctamente.",
        "sucursal_id": sucursal_id,
        "producto_id": producto_id,
        "cantidad": inventario.cantidad
    }
    


# REGISTRAR ENTRADA DE MERCANCÍA LOCAL

@app.post("/mercancia/entradas")
def registrar_entrada_mercancia(
    datos: EntradaMercanciaCrear,
    db: Session = Depends(obtener_db)
):

    try:

        # 1. Verificar que exista la sucursal
        sucursal = db.query(Sucursal).filter(
            Sucursal.id == datos.sucursal_id
        ).first()

        if not sucursal:
            raise HTTPException(
                status_code=404,
                detail="Sucursal no encontrada."
            )

        if not sucursal.activa:
            raise HTTPException(
                status_code=400,
                detail="La sucursal está inactiva."
            )

        # 2. Buscar el producto por su SKU
        producto = db.query(Producto).filter(
            Producto.sku == datos.sku
        ).first()

        # 3. Si no existe, registrar el producto nuevo
        if not producto:

            if not datos.nombre or datos.precio is None:
                raise HTTPException(
                    status_code=400,
                    detail="Para crear un producto nuevo se requiere nombre y precio."
                )

            producto = Producto(
                sku=datos.sku,
                nombre=datos.nombre,
                descripcion=datos.descripcion,
                precio=datos.precio,
                activo=True
            )

            db.add(producto)
            db.flush()

            tipo_operacion = "producto_nuevo"

        else:
            tipo_operacion = "ingreso_existente"

        # 4. Buscar el inventario de la sucursal
        inventario = db.query(Inventario).filter(
            Inventario.sucursal_id == datos.sucursal_id,
            Inventario.producto_id == producto.id
        ).with_for_update().first()

        # 5. Sumar las unidades recibidas
        if inventario:

            inventario.cantidad += datos.cantidad

        else:

            inventario = Inventario(
                sucursal_id=datos.sucursal_id,
                producto_id=producto.id,
                cantidad=datos.cantidad
            )

            db.add(inventario)

        # 6. Registrar la operación pendiente de sincronización
        entrada = models.EntradaMercancia(
            codigo_operacion=str(uuid4()),
            sucursal_id=datos.sucursal_id,
            producto_id=producto.id,
            cantidad=datos.cantidad,
            estado="pendiente_sincronizacion"
        )

        db.add(entrada)

        # 7. Confirmar los cambios en la base local
        db.commit()
        db.refresh(entrada)

        return {
            "mensaje": "Entrada de mercancía registrada correctamente.",
            "tipo_operacion": tipo_operacion,
            "entrada_id": entrada.id,
            "codigo_operacion": entrada.codigo_operacion,
            "producto": producto.nombre,
            "sku": producto.sku,
            "cantidad_ingresada": datos.cantidad,
            "inventario_actual": inventario.cantidad,
            "estado": entrada.estado
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as error:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Error al registrar la entrada de mercancía: {str(error)}"
        )    
    
    
# REGISTRAR VENTA LOCAL

@app.post("/ventas/")
def registrar_venta_local(
    datos: VentaCrear,
    db: Session = Depends(obtener_db)
):

    try:
        # Verificar que la sucursal corresponda
        sucursal = db.query(Sucursal).filter(
            Sucursal.id == datos.sucursal_id
        ).first()

        if not sucursal:
            raise HTTPException(
                status_code=404,
                detail="Sucursal no encontrada"
            )

        if not sucursal.activa:
            raise HTTPException(
                status_code=400,
                detail="La sucursal está inactiva"
            )

        if not datos.productos:
            raise HTTPException(
                status_code=400,
                detail="La venta debe incluir productos"
            )

        # Evitar productos repetidos
        ids = [p.producto_id for p in datos.productos]

        if len(ids) != len(set(ids)):
            raise HTTPException(
                status_code=400,
                detail="No repitas productos en la venta"
            )

        detalles = []
        total = Decimal("0.00")

        # Validar existencias
        for item in datos.productos:

            inventario = db.query(Inventario).filter(
                Inventario.sucursal_id == datos.sucursal_id,
                Inventario.producto_id == item.producto_id
            ).with_for_update().first()

            if not inventario:
                raise HTTPException(
                    status_code=404,
                    detail=f"Inventario no encontrado para producto {item.producto_id}"
                )

            if inventario.cantidad < item.cantidad:
                raise HTTPException(
                    status_code=400,
                    detail=f"Stock insuficiente. Disponible: {inventario.cantidad}"
                )

            producto = db.query(Producto).filter(
                Producto.id == item.producto_id,
                Producto.activo == True
            ).first()

            if not producto:
                raise HTTPException(
                    status_code=404,
                    detail="Producto inexistente o inactivo"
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

        # Crear venta local
        venta = Venta(
            codigo_operacion=str(uuid4()),
            sucursal_id=datos.sucursal_id,
            total=total,
            estado="pendiente_sincronizacion"
        )

        db.add(venta)
        db.flush()

        # Registrar detalles y descontar inventario
        for detalle in detalles:

            detalle["inventario"].cantidad -= detalle["cantidad"]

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
            "mensaje": "Venta registrada en la sucursal",
            "venta_id": venta.id,
            "codigo_operacion": venta.codigo_operacion,
            "sucursal_id": venta.sucursal_id,
            "total": float(venta.total),
            "estado": venta.estado
        }

    except Exception:
        db.rollback()
        raise
    
    
@app.get("/ventas/pendientes")
def listar_ventas_pendientes():
    db = LocalSession()

    try:
        ventas = db.query(models.Venta).filter(
            models.Venta.estado == "pendiente_sincronizacion"
        ).all()

        resultado = []

        for venta in ventas:
            detalles = db.query(models.DetalleVenta).filter(
                models.DetalleVenta.venta_id == venta.id
            ).all()

            resultado.append({
                "venta_id": venta.id,
                "codigo_operacion": venta.codigo_operacion,
                "sucursal_id": venta.sucursal_id,
                "total": float(venta.total),
                "fecha": venta.fecha.isoformat() if venta.fecha else None,
                "estado": venta.estado,
                "detalles": [
                    {
                        "producto_id": detalle.producto_id,
                        "cantidad": detalle.cantidad,
                        "precio_unitario": float(detalle.precio_unitario),
                        "subtotal": float(detalle.subtotal)
                    }
                    for detalle in detalles
                ]
            })

        return resultado

    finally:
        db.close()
        


# CONSULTAR ENTRADAS DE MERCANCÍA PENDIENTES

@app.get("/mercancia/entradas/pendientes")
def listar_entradas_pendientes(
    db: Session = Depends(obtener_db)
):

    entradas = (
        db.query(
            models.EntradaMercancia,
            models.Producto
        )
        .join(
            models.Producto,
            models.EntradaMercancia.producto_id == models.Producto.id
        )
        .filter(
            models.EntradaMercancia.estado == "pendiente_sincronizacion"
        )
        .order_by(
            models.EntradaMercancia.id.asc()
        )
        .all()
    )

    return [
        {
            "entrada_id": entrada.id,
            "codigo_operacion": entrada.codigo_operacion,
            "producto": producto.nombre,
            "sku": producto.sku,
            "cantidad": entrada.cantidad,
            "estado": entrada.estado
        }
        for entrada, producto in entradas
    ]
            

# SINCRONIZACIÓN GENERAL

@app.post("/sincronizacion/ejecutar")
def ejecutar_sincronizacion():

    try:

        resultado = sincronizar_todo()

        ventas = resultado["ventas"]
        entradas = resultado["entradas"]

        return {
            "mensaje": resultado["mensaje"],

            "ventas_sincronizadas": ventas["ventas_sincronizadas"],
            "ventas_con_error": ventas["ventas_con_error"],

            "entradas_sincronizadas": entradas["entradas_sincronizadas"],
            "entradas_con_error": entradas["entradas_con_error"],

            "resultados_ventas": ventas.get("resultados", []),
            "resultados_entradas": entradas.get("resultados", [])
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Error ejecutando la sincronización: {str(error)}"
        )      
        
        

# RESUMEN GERENCIAL DE LA SUCURSAL

@app.get("/dashboard/resumen")
def obtener_resumen_dashboard():

    db = LocalSession()

    try:

        productos = db.query(models.Producto).filter(
            models.Producto.activo == True
        ).count()

        inventarios = db.query(models.Inventario).all()

        total_unidades = sum(
            inventario.cantidad for inventario in inventarios
        )

        ventas = db.query(models.Venta).all()

        total_ventas = len(ventas)

        valor_total = sum(
            float(venta.total) for venta in ventas
        )

        ventas_pendientes = sum(
            1 for venta in ventas
            if venta.estado == "pendiente_sincronizacion"
        )

        ventas_sincronizadas = sum(
            1 for venta in ventas
            if venta.estado == "sincronizada"
        )

        return {
            "productos": productos,
            "unidades_disponibles": total_unidades,
            "total_ventas": total_ventas,
            "valor_total_vendido": valor_total,
            "ventas_pendientes": ventas_pendientes,
            "ventas_sincronizadas": ventas_sincronizadas
        }

    finally:
        db.close()
        
        
# ==========================================
# MÓDULO DE REPORTES
# ==========================================

@app.get("/reportes/resumen")
def obtener_reporte_resumen():

    db = LocalSession()

    try:
        # Consultar todas las ventas locales
        ventas = db.query(models.Venta).all()

        total_ventas = len(ventas)

        ingresos_generados = sum(
            float(venta.total) for venta in ventas
        )

        ventas_pendientes = sum(
            1 for venta in ventas
            if venta.estado == "pendiente_sincronizacion"
        )

        # Consultar inventario y productos
        inventarios = (
            db.query(models.Inventario, models.Producto)
            .join(
                models.Producto,
                models.Inventario.producto_id == models.Producto.id
            )
            .all()
        )

        reporte_inventario = []

        for inventario, producto in inventarios:

            if inventario.cantidad == 0:
                estado = "Agotado"
            elif inventario.cantidad <= 5:
                estado = "Stock bajo"
            else:
                estado = "Disponible"

            reporte_inventario.append({
                "sku": producto.sku,
                "producto": producto.nombre,
                "existencias": inventario.cantidad,
                "estado": estado
            })

        return {
            "total_ventas": total_ventas,
            "ingresos_generados": ingresos_generados,
            "ventas_pendientes": ventas_pendientes,
            "inventario": reporte_inventario
        }

    finally:
        db.close()        