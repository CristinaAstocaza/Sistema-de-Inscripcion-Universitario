from pydantic import BaseModel

class SolicitarOtpRequest(BaseModel):
    dni: str

class SolicitarOtpResponse(BaseModel):
    success: bool
    correo_enmascarado: str
    mensaje: str = "Código enviado"

class ValidarOtpRequest(BaseModel):
    dni: str
    codigo: str

class ValidarOtpResponse(BaseModel):
    success: bool
    mensaje: str
