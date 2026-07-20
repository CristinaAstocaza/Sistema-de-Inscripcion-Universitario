from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.documento import Documento
from app.utils.file_handler import save_upload_file, get_file_path, delete_from_cloudinary
from app.utils.security import get_current_admin
from pydantic import BaseModel

router = APIRouter(prefix="/documentos", tags=["Documentos"])


class DocumentoOut(BaseModel):
    id: int
    postulante_id: int
    tipo_documento: str
    nombre_archivo: str
    ruta_archivo: str
    model_config = {"from_attributes": True}


@router.post(
    "/upload",
    response_model=DocumentoOut,
    status_code=status.HTTP_201_CREATED,
    summary="Subir un documento del postulante",
)
async def subir_documento(
    postulante_id: int = Form(...),
    tipo_documento: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """
    Sube un archivo (PDF/imagen) y lo asocia a un postulante.
    tipo_documento puede ser: DNI, certificado_estudios, compromiso_estudios,
    declaracion_antecedentes, declaracion_veracidad
    """
    from app.models.postulante import Postulante
    postulante = db.query(Postulante).filter(Postulante.id == postulante_id).first()
    if not postulante:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Postulante {postulante_id} no encontrado"
        )

    nombre_archivo, ruta = await save_upload_file(file, postulante.nro_documento, tipo_documento)

    # Eliminar documento anterior del mismo tipo si existe
    doc_anterior = db.query(Documento).filter(
        Documento.postulante_id == postulante_id,
        Documento.tipo_documento == tipo_documento,
    ).first()
    if doc_anterior:
        if doc_anterior.ruta_archivo.startswith("http"):
            delete_from_cloudinary(doc_anterior.ruta_archivo)
        db.delete(doc_anterior)

    documento = Documento(
        postulante_id=postulante_id,
        tipo_documento=tipo_documento,
        nombre_archivo=nombre_archivo,
        ruta_archivo=ruta,
        content_type=file.content_type,
    )
    db.add(documento)

    if postulante.estado_registro == "Observado":
        postulante.estado_registro = "Pendiente"

    db.commit()
    db.refresh(documento)
    return documento


@router.get(
    "/{documento_id}",
    summary="Descargar un documento (requiere JWT)",
)
def descargar_documento(
    documento_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_admin),
):
    """Permite al admin descargar un documento de un postulante."""
    doc = db.query(Documento).filter(Documento.id == documento_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Documento no encontrado")

    file_path = get_file_path(doc.ruta_archivo)
    if not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Archivo no encontrado en disco")

    return FileResponse(
        path=str(file_path),
        filename=doc.nombre_archivo,
        media_type=doc.content_type or "application/octet-stream",
    )


@router.delete(
    "/{documento_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar un documento del postulante",
)
def eliminar_documento(
    documento_id: int,
    db: Session = Depends(get_db),
):
    """Elimina un documento de un postulante (de la BD y de Cloudinary si aplica)."""
    doc = db.query(Documento).filter(Documento.id == documento_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Documento no encontrado")

    # Eliminar de Cloudinary si es una URL remota
    if doc.ruta_archivo and doc.ruta_archivo.startswith("http"):
        delete_from_cloudinary(doc.ruta_archivo)

    db.delete(doc)
    db.commit()
    return None
