from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.postulante import PostulanteCreate, PostulanteOut, EstadoVerificacionOut
from app.services import postulante_service

router = APIRouter(prefix="/postulantes", tags=["Postulantes"])


@router.post(
    "",
    response_model=PostulanteOut,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar nuevo postulante",
)
async def registrar_postulante(data: PostulanteCreate, db: Session = Depends(get_db)):
    """
    Registra un nuevo postulante con toda su información personal, educativa
    y de familiar/apoderado. Retorna el postulante creado con su ID.
    """
    return await postulante_service.crear_postulante(db, data)


@router.put(
    "/{postulante_id}",
    response_model=PostulanteOut,
    summary="Actualizar un postulante existente",
)
async def actualizar_postulante(postulante_id: int, data: PostulanteCreate, db: Session = Depends(get_db)):
    """
    Actualiza la información de un postulante.
    """
    return await postulante_service.actualizar_postulante(db, postulante_id, data)


@router.get(
    "/{postulante_id}",
    response_model=PostulanteOut,
    summary="Ver datos de un postulante por ID",
)
def ver_postulante(postulante_id: int, db: Session = Depends(get_db)):
    """Obtiene el detalle completo de un postulante por su ID."""
    return postulante_service.obtener_postulante_por_id(db, postulante_id)


@router.get(
    "/documento/{nro_documento}",
    response_model=PostulanteOut,
    summary="Buscar postulante por número de documento",
)
def buscar_por_documento(nro_documento: str, db: Session = Depends(get_db)):
    """Busca un postulante por su número de DNI o documento de identidad."""
    return postulante_service.obtener_postulante_por_documento(db, nro_documento)


@router.get(
    "/verificar-estado/{dni}",
    response_model=EstadoVerificacionOut,
    summary="Verificar si los documentos del postulante tienen observaciones",
)
def verificar_estado_documentos(dni: str, db: Session = Depends(get_db)):
    from app.models.postulante import Postulante
    postulante = db.query(Postulante).filter(Postulante.nro_documento == dni).first()
    if not postulante:
        raise HTTPException(status_code=404, detail="Postulante no encontrado")
        
    observaciones = []
    estado_global = "validado"
    
    for doc in postulante.documentos:
        estado_doc = (doc.estado_documento or "pendiente").lower()
        if estado_doc == "observado":
            estado_global = "observado"
            observaciones.append({
                "tipo_documento": doc.tipo_documento,
                "observacion": doc.observacion or "Revisión necesaria"
            })
        elif estado_doc == "pendiente" and estado_global != "observado":
            estado_global = "pendiente"
            
    return {
        "dni": dni,
        "estado_global": estado_global,
        "observaciones": observaciones
    }
