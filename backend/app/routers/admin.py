from typing import Optional, List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.postulante import PostulanteOut, PostulanteListItem, ObservacionDocumentosRequest
from app.services import postulante_service
from app.utils.security import get_current_admin
from app.utils.email import enviar_correo_observacion
from fastapi import HTTPException

router = APIRouter(prefix="/admin", tags=["Administración"], dependencies=[Depends(get_current_admin)])


@router.get(
    "/postulantes",
    response_model=List[PostulanteListItem],
    summary="Listar todos los postulantes (requiere JWT)",
)
def listar_postulantes(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    search: Optional[str] = Query(None, description="Buscar por nombre, DNI o correo"),
    estado_registro: Optional[str] = Query(None, description="Filtrar por estado: Pendiente / Completo"),
    pago_validado: Optional[bool] = Query(None, description="Filtrar por pago validado"),
    escuela_profesional: Optional[str] = Query(None, description="Filtrar por escuela profesional"),
    db: Session = Depends(get_db),
):
    """
    Retorna la lista de postulantes con filtros opcionales.
    Requiere autenticación JWT de administrador.
    """
    return postulante_service.listar_postulantes(
        db=db,
        skip=skip,
        limit=limit,
        search=search,
        estado_registro=estado_registro,
        pago_validado=pago_validado,
        escuela_profesional=escuela_profesional,
    )


@router.get(
    "/postulantes/{postulante_id}",
    response_model=PostulanteOut,
    summary="Ver detalle completo de un postulante (requiere JWT)",
)
def ver_postulante_admin(postulante_id: int, db: Session = Depends(get_db)):
    """Retorna todos los datos del postulante incluyendo familiares, pagos y documentos."""
    postulante = postulante_service.obtener_postulante_por_id(db, postulante_id)
    print("--- LOG DOCUMENTOS ADMIN ---")
    for doc in postulante.documentos:
        print(f"Tipo: {doc.tipo_documento} | URL: {doc.ruta_archivo}")
    return postulante


@router.patch(
    "/postulantes/{postulante_id}/estado",
    response_model=PostulanteOut,
    summary="Cambiar estado de registro (requiere JWT)",
)
def cambiar_estado(
    postulante_id: int,
    estado: str = Query(..., description="Nuevo estado: Pendiente / Completo"),
    db: Session = Depends(get_db),
):
    """Cambia el estado de registro de un postulante."""
    return postulante_service.cambiar_estado_postulante(db, postulante_id, estado)


@router.patch(
    "/postulantes/{postulante_id}/validar-pago",
    response_model=PostulanteOut,
    summary="Validar pago de un postulante (requiere JWT)",
)
def validar_pago(postulante_id: int, db: Session = Depends(get_db)):
    """Marca el pago del postulante como validado y su estado como Completo."""
    return postulante_service.validar_pago_postulante(db, postulante_id)


@router.post(
    "/postulantes/{postulante_id}/observar-documentos",
    summary="Registrar observación en documentos y enviar correo (requiere JWT)"
)
def observar_documentos(
    postulante_id: int,
    req: ObservacionDocumentosRequest,
    db: Session = Depends(get_db)
):
    """Marca documentos específicos como 'Observado', guarda el comentario y envía un correo al postulante."""
    postulante = postulante_service.obtener_postulante_por_id(db, postulante_id)
    if not postulante:
        raise HTTPException(status_code=404, detail="Postulante no encontrado")

    docs_observados = []
    
    # 1. Actualizar estado en la BD para cada documento enviado en el request
    for doc in postulante.documentos:
        # req.documentos tiene el nombre amigable (ej. "Documento Nacional de Identidad (DNI)") o el tipo.
        # En el frontend, el array "documentos" de requeridos usa "label" como "name" (ej. "Documento Nacional de Identidad (DNI)").
        # Mapeemos basándonos en el label esperado del frontend o ajustemos esto.
        # En StudentDetailModal: doc.name es "Documento Nacional de Identidad (DNI)".
        # Es mejor que el frontend nos envíe el tipo_documento real (ej. "DNI"), 
        # pero asumamos que el frontend enviará el "tipo_documento" directamente si lo cambiamos.
        # Cambiaremos el frontend para que envíe `doc.type` en lugar de `doc.name`.
        if doc.tipo_documento in req.documentos:
            doc.estado_documento = "observado"
            doc.observacion = req.comentario
            docs_observados.append(doc.tipo_documento)
            
    if not docs_observados:
        raise HTTPException(status_code=400, detail="No se encontraron documentos válidos para observar.")

    postulante.estado_registro = "Observado"
    db.commit()

    # 2. Enviar correo
    if postulante.correo:
        nombres_completos = f"{postulante.nombres} {postulante.apellido_paterno}"
        docs_str = ", ".join(docs_observados)
        enviar_correo_observacion(postulante.correo, nombres_completos, docs_str, req.comentario)

    return {"message": "Observación registrada y correo enviado correctamente."}
