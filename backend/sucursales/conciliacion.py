import httpx

from sqlalchemy import text

from backend.core.local_database import LocalSession


URL_CENTRAL = "http://127.0.0.1:8000"


def conciliar_inventarios(sucursal_id: int = 1):

    db = LocalSession()

    try:
        # 1. Consultar inventario local
        inventarios_locales = db.execute(
            text("""
                SELECT
                    p.id AS producto_id,
                    p.nombre AS producto,
                    p.sku,
                    i.cantidad
                FROM inventarios i
                INNER JOIN productos p ON p.id = i.producto_id
                WHERE i.sucursal_id = :sucursal_id
            """),
            {"sucursal_id": sucursal_id}
        ).mappings().all()

        inventario_local = {
            item["sku"]: item
            for item in inventarios_locales
        }

        # 2. Consultar inventario central
        respuesta = httpx.get(
            f"{URL_CENTRAL}/inventarios/sucursal/{sucursal_id}",
            timeout=10.0
        )

        respuesta.raise_for_status()

        inventarios_centrales = respuesta.json()

        inventario_central = {
            item["sku"]: item
            for item in inventarios_centrales
        }

        # 3. Comparar inventarios
        productos = set(inventario_local) | set(inventario_central)

        resultados = []

        for sku in sorted(productos):

            local = inventario_local.get(sku)
            central = inventario_central.get(sku)

            cantidad_local = local["cantidad"] if local else 0
            cantidad_central = central["cantidad"] if central else 0

            nombre = (
                local["producto"] if local
                else central["producto"]
            )

            diferencia = cantidad_local - cantidad_central

            resultados.append({
                "sku": sku,
                "producto": nombre,
                "cantidad_local": cantidad_local,
                "cantidad_central": cantidad_central,
                "diferencia": diferencia,
                "estado": (
                    "coincide" if diferencia == 0
                    else "inconsistencia"
                )
            })

        # 4. Identificar inconsistencias
        inconsistencias = [
            item for item in resultados
            if item["estado"] == "inconsistencia"
        ]

        # 5. Generar reporte
        return {
            "mensaje": "Conciliación de inventarios finalizada.",
            "sucursal_id": sucursal_id,
            "productos_comparados": len(resultados),
            "productos_con_inconsistencias": len(inconsistencias),
            "inventario_coincide": len(inconsistencias) == 0,
            "resultados": resultados
        }

    finally:
        db.close()


if __name__ == "__main__":

    resultado = conciliar_inventarios(1)

    print("\nRESULTADO DE CONCILIACIÓN")
    print(resultado)