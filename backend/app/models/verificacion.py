from sqlalchemy import Column, String, Integer, DateTime, Enum, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from app.database import Base
import enum
import uuid
from datetime import datetime

class EstadoVerificacion(str, enum.Enum):
    pendiente = "pendiente"
    pendiente_movil = "pendiente_movil"
    procesando_ia = "procesando_ia"
    aprobado = "aprobado"
    rechazado = "rechazado"
    en_revision = "en_revision"

class DiccionarioDistractor(Base):
    __tablename__ = "diccionario_distractores"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    categoria = Column(String(50), nullable=False, index=True)
    valor_distractor = Column(String(255), nullable=False)

class SesionVerificacion(Base):
    __tablename__ = "sesiones_verificacion"

    id_sesion = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dni = Column(String(8), nullable=False, index=True)
    datos_normalizados = Column(JSONB, nullable=False)
    cuestionario_generado = Column(JSONB, nullable=False)
    preguntas_mostradas = Column(JSONB, default=list, nullable=False)
    foto_url = Column(String(255), nullable=True)
    intentos = Column(Integer, default=0, nullable=False)
    fecha_expiracion = Column(DateTime, nullable=False)
    estado = Column(Enum(EstadoVerificacion), default=EstadoVerificacion.pendiente, nullable=False)
    creado_en = Column(DateTime, default=datetime.utcnow, nullable=False)
