from backend.core.database import SessionLocal
from backend.core.local_database import LocalSession

from backend.core.models import (
    Producto,
    Sucursal,
    Inventario
)


def cargar_datos_iniciales():

    central = SessionLocal()
    local = LocalSession()

    try:
        # Copiar productos de la central
        productos = central.query(Producto).all()

        for producto in productos:

            existente = local.query(Producto).filter(
                Producto.id == producto.id
            ).first()

            if not existente:
                nuevo_producto = Producto(
                    id=producto.id,
                    sku=producto.sku,
                    nombre=producto.nombre,
                    descripcion=producto.descripcion,
                    precio=producto.precio,
                    activo=producto.activo
                )

                local.add(nuevo_producto)

        local.flush()

        # Copiar la primera sucursal
        sucursal = central.query(Sucursal).filter(
            Sucursal.id == 1
        ).first()

        if not sucursal:
            raise Exception("No existe la sucursal 1 en la central")

        existente = local.query(Sucursal).filter(
            Sucursal.id == sucursal.id
        ).first()

        if not existente:
            nueva_sucursal = Sucursal(
                id=sucursal.id,
                codigo=sucursal.codigo,
                nombre=sucursal.nombre,
                direccion=sucursal.direccion,
                activa=sucursal.activa
            )

            local.add(nueva_sucursal)

        local.flush()

        # Copiar inventario de la primera sucursal
        inventarios = central.query(Inventario).filter(
            Inventario.sucursal_id == 1
        ).all()

        for inventario in inventarios:

            existente = local.query(Inventario).filter(
                Inventario.sucursal_id == 1,
                Inventario.producto_id == inventario.producto_id
            ).first()

            if not existente:
                nuevo_inventario = Inventario(
                    id=inventario.id,
                    sucursal_id=inventario.sucursal_id,
                    producto_id=inventario.producto_id,
                    cantidad=inventario.cantidad
                )

                local.add(nuevo_inventario)

        local.commit()

        print("Datos iniciales cargados correctamente.")
        print(f"Productos copiados: {len(productos)}")
        print(f"Inventarios encontrados: {len(inventarios)}")

    except Exception as error:
        local.rollback()
        print("Error al cargar los datos:", error)

    finally:
        central.close()
        local.close()


if __name__ == "__main__":
    cargar_datos_iniciales()