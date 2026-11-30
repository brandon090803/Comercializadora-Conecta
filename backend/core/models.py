from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    Numeric,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    func
)

from backend.core.database import Base



# TABLA: SUCURSALES

class Sucursal(Base):
    __tablename__ = "sucursales"

    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(20), unique=True, nullable=False)
    nombre = Column(String(100), nullable=False)
    direccion = Column(String(200))
    activa = Column(Boolean, default=True, nullable=False)



# TABLA: PRODUCTOS

class Producto(Base):
    __tablename__ = "productos"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(50), unique=True, nullable=False)
    nombre = Column(String(150), nullable=False)
    descripcion = Column(String(300))
    precio = Column(Numeric(12, 2), nullable=False)
    activo = Column(Boolean, default=True, nullable=False)

    __table_args__ = (
        CheckConstraint("precio >= 0", name="check_precio_positivo"),
    )



# TABLA: INVENTARIOS


class Inventario(Base):
    __tablename__ = "inventarios"

    id = Column(Integer, primary_key=True, index=True)

    sucursal_id = Column(
        Integer,
        ForeignKey("sucursales.id"),
        nullable=False
    )

    producto_id = Column(
        Integer,
        ForeignKey("productos.id"),
        nullable=False
    )

    cantidad = Column(Integer, default=0, nullable=False)

    actualizado_en = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )

    __table_args__ = (
        UniqueConstraint(
            "sucursal_id",
            "producto_id",
            name="uq_inventario_sucursal_producto"
        ),
        CheckConstraint(
            "cantidad >= 0",
            name="check_inventario_no_negativo"
        ),
    )



# TABLA: USUARIOS

class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(120), nullable=False)
    correo = Column(String(150), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    rol = Column(String(30), nullable=False)

    sucursal_id = Column(
        Integer,
        ForeignKey("sucursales.id"),
        nullable=True
    )

    activo = Column(Boolean, default=True, nullable=False)
    
    
    
# ==========================================
# TABLA: VENTAS
# ==========================================

class Venta(Base):
    __tablename__ = "ventas"

    id = Column(Integer, primary_key=True, index=True)

    codigo_operacion = Column(
        String(100),
        unique=True,
        nullable=False
    )

    sucursal_id = Column(
        Integer,
        ForeignKey("sucursales.id"),
        nullable=False
    )

    total = Column(
        Numeric(12, 2),
        nullable=False
    )

    estado = Column(
        String(30),
        default="completada",
        nullable=False
    )

    fecha = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )



# TABLA: DETALLES DE VENTAS

class DetalleVenta(Base):
    __tablename__ = "detalle_ventas"

    id = Column(Integer, primary_key=True, index=True)

    venta_id = Column(
        Integer,
        ForeignKey("ventas.id"),
        nullable=False
    )

    producto_id = Column(
        Integer,
        ForeignKey("productos.id"),
        nullable=False
    )

    cantidad = Column(
        Integer,
        nullable=False
    )

    precio_unitario = Column(
        Numeric(12, 2),
        nullable=False
    )

    subtotal = Column(
        Numeric(12, 2),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "cantidad > 0",
            name="check_detalle_cantidad_positiva"
        ),
    )
    
    
# ==========================================
# TABLA: ENTRADAS DE MERCANCÍA
# ==========================================

class EntradaMercancia(Base):
    __tablename__ = "entradas_mercancia"

    id = Column(Integer, primary_key=True, index=True)

    codigo_operacion = Column(
        String(100),
        unique=True,
        nullable=False
    )

    sucursal_id = Column(
        Integer,
        ForeignKey("sucursales.id"),
        nullable=False
    )

    producto_id = Column(
        Integer,
        ForeignKey("productos.id"),
        nullable=False
    )

    cantidad = Column(
        Integer,
        nullable=False
    )

    estado = Column(
        String(30),
        default="pendiente_sincronizacion",
        nullable=False
    )

    fecha = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "cantidad > 0",
            name="check_entrada_cantidad_positiva"
        ),
    )    