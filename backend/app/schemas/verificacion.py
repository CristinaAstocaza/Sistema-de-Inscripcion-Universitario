from pydantic import BaseModel, Field
from typing import List, Optional, Any
from datetime import datetime
from uuid import UUID

# DTOs de las fuentes
class SunatDTO(BaseModel):
    tiene_ruc: bool
    estado: str
    condicion: str
    ubigeo_departamento: Optional[str] = None
    ubigeo_provincia: Optional[str] = None
    ubigeo_distrito: Optional[str] = None

class SuneduDTO(BaseModel):
    tiene_estudios: bool
    universidad: Optional[str] = None
    carrera: Optional[str] = None
    grado: Optional[str] = None

class EssaludDTO(BaseModel):
    esta_afiliado: bool
    centro_asistencial: Optional[str] = None

class MtcDTO(BaseModel):
    tiene_licencia: bool
    categoria: Optional[str] = None
    estado_licencia: Optional[str] = None

class DatosNormalizadosDTO(BaseModel):
    dni: str
    sunat: SunatDTO
    sunedu: SuneduDTO
    essalud: EssaludDTO
    mtc: MtcDTO

# Esquemas de Request / Response (Frontend)
class IniciarVerificacionRequest(BaseModel):
    dni: Optional[str] = None

class OpcionPregunta(BaseModel):
    id_opcion: str
    texto: str

class PreguntaFrontend(BaseModel):
    id_pregunta: str
    enunciado: str
    opciones: List[OpcionPregunta]

class IniciarVerificacionResponse(BaseModel):
    id_sesion: UUID
    expira_en_segundos: int = 90
    preguntas: List[PreguntaFrontend]
    mensaje: Optional[str] = None

class RespuestaUsuario(BaseModel):
    id_pregunta: str
    id_opcion: str

class EvaluarVerificacionRequest(BaseModel):
    respuestas: List[RespuestaUsuario]

class EvaluarVerificacionResponse(BaseModel):
    aprobado: bool
    puntaje: int
    intentos: int
    mensaje_especial: Optional[str] = None

class SubirFotoRequest(BaseModel):
    id_sesion: UUID
    dni: str
    foto_base64: str

class VerificacionBiometricaRequest(BaseModel):
    id_sesion: UUID
    dni: str
    selfie_base64: str
    dni_base64: str
    dni_frontal_base64: str
