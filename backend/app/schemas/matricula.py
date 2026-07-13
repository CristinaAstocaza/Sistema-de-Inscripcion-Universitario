from pydantic import BaseModel, Field
from typing import Optional

class SubirFotoOficialRequest(BaseModel):
    dni: str
    foto_base64: str

class GuardarDatosMatriculaRequest(BaseModel):
    dni: str = Field(..., min_length=8, max_length=8)
    nombres: str
    apellidos: str
    correo: str
    telefono: str
    carrera: str
    foto_fotocheck_url: str
