from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.core.database import SessionLocal
from backend.core.models import Sucursal

router = APIRouter(prefix="/sucursales", tags=["Sucursales"])


def obtener_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/")
def crear_sucursal(
    codigo: str,
    nombre: str,
    direccion: str = "",
    db: Session = Depends(obtener_db)
):
    existente = db.query(Sucursal).filter(
        Sucursal.codigo == codigo
    ).first()

    if existente:
        raise HTTPException(
            status_code=400,
            detail="La sucursal ya existe"
        )

    sucursal = Sucursal(
        codigo=codigo,
        nombre=nombre,
        direccion=direccion
    )

    db.add(sucursal)
    db.commit()
    db.refresh(sucursal)

    return {
        "mensaje": "Sucursal registrada correctamente",
        "id": sucursal.id,
        "codigo": sucursal.codigo,
        "nombre": sucursal.nombre
    }


@router.get("/")
def listar_sucursales(db: Session = Depends(obtener_db)):
    sucursales = db.query(Sucursal).all()

    return [
        {
            "id": s.id,
            "codigo": s.codigo,
            "nombre": s.nombre,
            "direccion": s.direccion,
            "activa": s.activa
        }
        for s in sucursales
    ]