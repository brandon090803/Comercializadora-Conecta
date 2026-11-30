import httpx

from backend.core.local_database import LocalSession
from backend.core import models


URL_CENTRAL = "http://127.0.0.1:8000"


def sincronizar_ventas():

    db = LocalSession()

    try:
        ventas = db.query(models.Venta).filter(
            models.Venta.estado == "pendiente_sincronizacion"
        ).order_by(models.Venta.id.asc()).all()

        if not ventas:
            return {
                "mensaje": "No hay ventas pendientes de sincronización.",
                "ventas_sincronizadas": 0,
                "ventas_con_error": 0
            }

        ventas_sincronizadas = 0
        ventas_con_error = 0
        resultados = []

        for venta in ventas:

            detalles = db.query(models.DetalleVenta).filter(
                models.DetalleVenta.venta_id == venta.id
            ).all()

            datos_venta = {
                "codigo_operacion": venta.codigo_operacion,
                "sucursal_id": venta.sucursal_id,
                "fecha": venta.fecha.isoformat() if venta.fecha else None,
                "detalles": [
                    {
                        "producto_id": detalle.producto_id,
                        "cantidad": detalle.cantidad,
                        "precio_unitario": float(detalle.precio_unitario)
                    }
                    for detalle in detalles
                ]
            }

            try:
                respuesta = httpx.post(
                    f"{URL_CENTRAL}/sincronizacion/ventas",
                    json=datos_venta,
                    timeout=10.0
                )

                respuesta.raise_for_status()

                confirmacion = respuesta.json()

                if confirmacion.get("estado") not in [
                    "sincronizada",
                    "ya_recibida"
                ]:
                    raise Exception(
                        "El servidor central no confirmó la venta."
                    )

                venta.estado = "sincronizada"
                db.commit()

                ventas_sincronizadas += 1

                resultados.append({
                    "venta_id": venta.id,
                    "codigo_operacion": venta.codigo_operacion,
                    "estado": "sincronizada"
                })

            except Exception as error:

                db.rollback()

                ventas_con_error += 1

                resultados.append({
                    "venta_id": venta.id,
                    "codigo_operacion": venta.codigo_operacion,
                    "estado": "pendiente_sincronizacion",
                    "error": str(error)
                })

        return {
            "mensaje": "Proceso de sincronización finalizado.",
            "ventas_sincronizadas": ventas_sincronizadas,
            "ventas_con_error": ventas_con_error,
            "resultados": resultados
        }

    finally:
        db.close()

    
    

# SINCRONIZAR ENTRADAS DE MERCANCÍA

def sincronizar_entradas():

    db = LocalSession()

    try:

        entradas = db.query(models.EntradaMercancia).filter(
            models.EntradaMercancia.estado == "pendiente_sincronizacion"
        ).order_by(
            models.EntradaMercancia.id.asc()
        ).all()

        if not entradas:
            return {
                "mensaje": "No hay entradas de mercancía pendientes.",
                "entradas_sincronizadas": 0,
                "entradas_con_error": 0,
                "resultados": []
            }

        entradas_sincronizadas = 0
        entradas_con_error = 0
        resultados = []

        for entrada in entradas:

            try:

                # Buscar los datos del producto local
                producto = db.query(models.Producto).filter(
                    models.Producto.id == entrada.producto_id
                ).first()

                if not producto:
                    raise Exception(
                        "No se encontró el producto asociado a la entrada."
                    )

                # Preparar información para el servidor central
                datos_entrada = {
                    "codigo_operacion": entrada.codigo_operacion,
                    "sucursal_id": entrada.sucursal_id,
                    "sku": producto.sku,
                    "cantidad": entrada.cantidad,
                    "nombre": producto.nombre,
                    "descripcion": producto.descripcion,
                    "precio": float(producto.precio),
                    "fecha": entrada.fecha.isoformat() if entrada.fecha else None
                }

                # Enviar entrada al servidor central
                respuesta = httpx.post(
                    f"{URL_CENTRAL}/sincronizacion/entradas",
                    json=datos_entrada,
                    timeout=10.0
                )

                respuesta.raise_for_status()

                confirmacion = respuesta.json()

                if confirmacion.get("estado") not in [
                    "sincronizada",
                    "ya_recibida"
                ]:
                    raise Exception(
                        "El servidor central no confirmó la entrada."
                    )

                # Marcar entrada como sincronizada localmente
                entrada.estado = "sincronizada"

                db.commit()

                entradas_sincronizadas += 1

                resultados.append({
                    "entrada_id": entrada.id,
                    "codigo_operacion": entrada.codigo_operacion,
                    "sku": producto.sku,
                    "cantidad": entrada.cantidad,
                    "estado": "sincronizada"
                })

            except Exception as error:

                db.rollback()

                entradas_con_error += 1

                resultados.append({
                    "entrada_id": entrada.id,
                    "codigo_operacion": entrada.codigo_operacion,
                    "estado": "pendiente_sincronizacion",
                    "error": str(error)
                })

        return {
            "mensaje": "Sincronización de entradas finalizada.",
            "entradas_sincronizadas": entradas_sincronizadas,
            "entradas_con_error": entradas_con_error,
            "resultados": resultados
        }

    finally:
        db.close()    
        
        
# ==========================================
# SINCRONIZACIÓN GENERAL
# ==========================================

def sincronizar_todo():

    print("\n================================")
    print("SINCRONIZACIÓN GENERAL")
    print("================================")

    # Sincronizar ventas
    resultado_ventas = sincronizar_ventas()

    # Sincronizar entradas de mercancía
    resultado_entradas = sincronizar_entradas()

    return {
        "mensaje": "Proceso general de sincronización finalizado.",

        "ventas": resultado_ventas,

        "entradas": resultado_entradas
    }


if __name__ == "__main__":

    resultado = sincronizar_todo()

    print("\nRESULTADO GENERAL")
    print(resultado)        