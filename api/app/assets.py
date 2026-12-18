import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from geoalchemy2.elements import WKTElement
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from .auth import Principal, require_principal
from .db import SessionLocal
from .models import Activo, Cliente


router = APIRouter(prefix="/clientes", tags=["activos"])


class ActivoCreate(BaseModel):
    nombre: str = Field(min_length=1, max_length=200)
    tipo: str = Field(min_length=1, max_length=100)
    longitud: float = Field(ge=-180, le=180)
    latitud: float = Field(ge=-90, le=90)


class ActivoResponse(BaseModel):
    id: uuid.UUID
    nombre: str
    tipo: str
    longitud: float
    latitud: float


def tenant_uuid(principal: Principal) -> uuid.UUID:
    try:
        return uuid.UUID(principal.tenant_id)
    except (ValueError, AttributeError):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="tenant_id inválido en el token")


def cliente_uuid(cliente_id: str) -> uuid.UUID:
    try:
        return uuid.UUID(cliente_id)
    except (ValueError, AttributeError):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="id de cliente inválido")


@router.get("/{cliente_id}/activos", response_model=list[ActivoResponse])
def listar_activos(
    cliente_id: str,
    principal: Principal = Depends(require_principal),
) -> list[ActivoResponse]:
    if SessionLocal is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Base de datos no configurada")
    tenant_id = tenant_uuid(principal)
    cliente_id_uuid = cliente_uuid(cliente_id)
    try:
        with SessionLocal() as session:
            cliente = session.scalar(
                select(Cliente).where(Cliente.id == cliente_id_uuid, Cliente.tenant_id == tenant_id)
            )
            if cliente is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cliente no encontrado")
            activos = session.scalars(
                select(Activo).where(
                    Activo.cliente_id == cliente_id_uuid,
                    Activo.tenant_id == tenant_id,
                )
            ).all()
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Base de datos no disponible") from exc
    return [
        ActivoResponse(
            id=a.id,
            nombre=a.nombre,
            tipo=a.tipo,
            longitud=float(a.longitud),
            latitud=float(a.latitud),
        )
        for a in activos
    ]


@router.post("/{cliente_id}/activos", response_model=ActivoResponse, status_code=status.HTTP_201_CREATED)
def crear_activo(
    cliente_id: str,
    payload: ActivoCreate,
    principal: Principal = Depends(require_principal),
) -> ActivoResponse:
    if SessionLocal is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Base de datos no configurada")
    tenant_id = tenant_uuid(principal)
    cliente_id_uuid = cliente_uuid(cliente_id)
    try:
        with SessionLocal() as session:
            cliente = session.scalar(
                select(Cliente).where(Cliente.id == cliente_id_uuid, Cliente.tenant_id == tenant_id)
            )
            if cliente is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cliente no encontrado")
            activo = Activo(
                tenant_id=tenant_id,
                cliente_id=cliente_id_uuid,
                nombre=payload.nombre,
                tipo=payload.tipo,
                longitud=payload.longitud,
                latitud=payload.latitud,
                ubicacion=WKTElement(f"POINT ({payload.longitud} {payload.latitud})", srid=4326),
            )
            session.add(activo)
            session.commit()
            session.refresh(activo)
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Base de datos no disponible") from exc
    return ActivoResponse(
        id=activo.id,
        nombre=activo.nombre,
        tipo=activo.tipo,
        longitud=float(activo.longitud),
        latitud=float(activo.latitud),
    )
