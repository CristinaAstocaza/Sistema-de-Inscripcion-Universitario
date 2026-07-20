import uuid
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Boolean, DateTime, Integer, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

if TYPE_CHECKING:
    from app.models.postulante import Postulante


class CodigoVerificacion(Base):
    __tablename__ = "codigos_verificacion"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    postulante_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("postulantes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    codigo: Mapped[str] = mapped_column(String(10), nullable=False)
    proposito: Mapped[str] = mapped_column(String(50), nullable=False)
    usado: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fecha_uso: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    fecha_expiracion: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    # Relación inversa
    postulante: Mapped["Postulante"] = relationship("Postulante")

    def is_expirado(self) -> bool:
        # Verifica si ya expiró (UTC). Usamos datetime.now(timezone.utc) para que sea offset-aware
        ahora = datetime.now(timezone.utc)
        # Si fecha_expiracion es naive (sqlite fallback), lo convertimos a aware
        expiracion = self.fecha_expiracion
        if expiracion.tzinfo is None:
            expiracion = expiracion.replace(tzinfo=timezone.utc)
        return ahora > expiracion


class IntentoValidacion(Base):
    __tablename__ = "intentos_validacion"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    postulante_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("postulantes.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    intentos: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    bloqueado_hasta: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    def incrementar_intentos(self):
        self.intentos += 1

    def bloquear(self, horas: int):
        self.bloqueado_hasta = datetime.now(timezone.utc) + timedelta(hours=horas)

    def is_bloqueado(self) -> bool:
        if self.bloqueado_hasta:
            ahora = datetime.now(timezone.utc)
            bloqueado_hasta = self.bloqueado_hasta
            if bloqueado_hasta.tzinfo is None:
                bloqueado_hasta = bloqueado_hasta.replace(tzinfo=timezone.utc)
            if ahora < bloqueado_hasta:
                return True
        return False
