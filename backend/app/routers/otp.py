import random
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.otp import SolicitarOtpRequest, SolicitarOtpResponse, ValidarOtpRequest, ValidarOtpResponse
from app.models.postulante import Postulante
from app.models.otp import CodigoVerificacion, IntentoValidacion

router = APIRouter(prefix="/otp", tags=["OTP"])

MAX_INTENTOS = 3
BLOQUEO_HORAS = 1  # Usaremos 1 hora para el ejemplo
OTP_EXPIRACION_MINUTOS = 10

def generar_codigo() -> str:
    return str(random.randint(100000, 999999))

def enmascarar_correo(correo: str) -> str:
    if not correo or "@" not in correo:
        return "correo no registrado"
    partes = correo.split("@")
    nombre = partes[0]
    if len(nombre) > 2:
        nombre = nombre[:2] + "***"
    else:
        nombre = nombre[0] + "***"
    return f"{nombre}@{partes[1]}"


@router.post("/solicitar", response_model=SolicitarOtpResponse)
def solicitar_otp(req: SolicitarOtpRequest, db: Session = Depends(get_db)):
    postulante = db.query(Postulante).filter(Postulante.nro_documento == req.dni).first()
    if not postulante:
        raise HTTPException(status_code=404, detail="Postulante no encontrado.")
    if not postulante.correo:
        raise HTTPException(status_code=400, detail="El postulante no tiene un correo registrado.")

    # Verificar si está bloqueado
    intento = db.query(IntentoValidacion).filter(IntentoValidacion.postulante_id == postulante.id).first()
    if intento and intento.is_bloqueado():
        ahora = datetime.now(timezone.utc)
        bloq_hasta = intento.bloqueado_hasta
        if bloq_hasta.tzinfo is None:
            bloq_hasta = bloq_hasta.replace(tzinfo=timezone.utc)
        tiempo_restante = (bloq_hasta - ahora).total_seconds() / 60
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail=f"Usuario bloqueado por demasiados intentos fallidos. Intente en {int(tiempo_restante)} minutos."
        )

    # Inhabilitar códigos anteriores no usados para este propósito
    codigos_viejos = db.query(CodigoVerificacion).filter(
        CodigoVerificacion.postulante_id == postulante.id,
        CodigoVerificacion.proposito == "EDICION_DOCUMENTOS",
        CodigoVerificacion.usado == False
    ).all()
    for cv in codigos_viejos:
        cv.usado = True # Marcamos como usado para que no sean válidos
    
    codigo = generar_codigo()
    nuevo_cv = CodigoVerificacion(
        postulante_id=postulante.id,
        codigo=codigo,
        proposito="EDICION_DOCUMENTOS",
        fecha_expiracion=datetime.now(timezone.utc) + timedelta(minutes=OTP_EXPIRACION_MINUTOS)
    )
    db.add(nuevo_cv)
    db.commit()

    # ENVÍO DE CORREO REAL
    from app.utils.email import enviar_correo_otp
    nombre_postulante = f"{postulante.nombres.split(' ')[0]} {postulante.apellido_paterno}"
    enviar_correo_otp(postulante.correo, codigo, nombre_postulante)

    return SolicitarOtpResponse(
        success=True, 
        correo_enmascarado=enmascarar_correo(postulante.correo)
    )


def registrar_intento_fallido(db: Session, postulante_id: int):
    intento = db.query(IntentoValidacion).filter(IntentoValidacion.postulante_id == postulante_id).first()
    if not intento:
        intento = IntentoValidacion(postulante_id=postulante_id)
        db.add(intento)
    
    intento.incrementar_intentos()
    if intento.intentos >= MAX_INTENTOS:
        intento.bloquear(BLOQUEO_HORAS)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail=f"Ha superado el número máximo de intentos. Cuenta bloqueada por {BLOQUEO_HORAS} hora(s)."
        )
    db.commit()


@router.post("/validar", response_model=ValidarOtpResponse)
def validar_otp(req: ValidarOtpRequest, db: Session = Depends(get_db)):
    postulante = db.query(Postulante).filter(Postulante.nro_documento == req.dni).first()
    if not postulante:
        raise HTTPException(status_code=404, detail="Postulante no encontrado.")

    # 1. Verificar si tiene un bloqueo activo por intentos fallidos
    intento = db.query(IntentoValidacion).filter(IntentoValidacion.postulante_id == postulante.id).first()
    if intento and intento.is_bloqueado():
        ahora = datetime.now(timezone.utc)
        bloq_hasta = intento.bloqueado_hasta
        if bloq_hasta.tzinfo is None:
            bloq_hasta = bloq_hasta.replace(tzinfo=timezone.utc)
        tiempo_restante = (bloq_hasta - ahora).total_seconds() / 60
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail=f"Usuario bloqueado por intentos fallidos. Intente en {int(tiempo_restante)} minutos."
        )

    # 2. Busca el último código generado que NO haya sido usado
    cv = db.query(CodigoVerificacion).filter(
        CodigoVerificacion.postulante_id == postulante.id,
        CodigoVerificacion.proposito == "EDICION_DOCUMENTOS",
        CodigoVerificacion.usado == False
    ).order_by(CodigoVerificacion.created_at.desc()).first()

    if not cv:
        raise HTTPException(status_code=404, detail="No hay ningún código pendiente para este usuario.")

    # 3. Valida si el código ya expiró
    if cv.is_expirado():
        registrar_intento_fallido(db, postulante.id)
        raise HTTPException(status_code=400, detail="El código de verificación ha expirado.")

    # 4. Valida si el código ingresado coincide
    if cv.codigo != req.codigo:
        registrar_intento_fallido(db, postulante.id)
        raise HTTPException(status_code=400, detail="El código ingresado es incorrecto.")

    # Éxito: Marcar como usado y reiniciar intentos
    cv.usado = True
    cv.fecha_uso = datetime.now(timezone.utc)
    
    if intento:
        intento.intentos = 0
        intento.bloqueado_hasta = None

    db.commit()

    return ValidarOtpResponse(success=True, mensaje="OTP válido. Acceso a edición concedido.")
