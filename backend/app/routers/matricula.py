from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
import cloudinary
import cloudinary.uploader

from app.database import get_db
from app.config import settings
from app.schemas.matricula import SubirFotoOficialRequest, GuardarDatosMatriculaRequest
from app.models.postulante import Postulante, EstadoRegistro

router = APIRouter(prefix="/api/matricula", tags=["Matricula"])

@router.post("/subir-foto-oficial")
async def subir_foto_oficial(req: SubirFotoOficialRequest):
    try:
        public_id = f"matricula_2026/{req.dni}/foto_oficial"
        resultado = cloudinary.uploader.upload(req.foto_base64, public_id=public_id, overwrite=True)
        return {"success": True, "url": resultado.get("secure_url")}
    except Exception as e:
        print("Error subiendo foto oficial:", str(e))
        raise HTTPException(status_code=500, detail="Error al subir la fotografía oficial.")

@router.post("/guardar-datos")
def guardar_datos(req: GuardarDatosMatriculaRequest, db: Session = Depends(get_db)):
    # Buscar si ya existe el postulante
    postulante = db.query(Postulante).filter_by(nro_documento=req.dni).first()
    
    # Dividir apellidos (asumimos que el primero es paterno para simplificar si vienen juntos, pero idealmente lo separamos por espacio)
    partes_apellidos = req.apellidos.strip().split(" ", 1)
    ap_paterno = partes_apellidos[0]
    ap_materno = partes_apellidos[1] if len(partes_apellidos) > 1 else ""

    if postulante:
        # Actualizar datos
        postulante.nombres = req.nombres
        postulante.apellido_paterno = ap_paterno
        postulante.apellido_materno = ap_materno
        postulante.correo = req.correo
        postulante.telefono1 = req.telefono
        postulante.escuela_profesional = req.carrera
        postulante.foto_fotocheck_url = req.foto_fotocheck_url
        postulante.estado_registro = EstadoRegistro.PENDIENTE.value
    else:
        # Crear nuevo
        postulante = Postulante(
            nro_documento=req.dni,
            nombres=req.nombres,
            apellido_paterno=ap_paterno,
            apellido_materno=ap_materno,
            correo=req.correo,
            telefono1=req.telefono,
            escuela_profesional=req.carrera,
            foto_fotocheck_url=req.foto_fotocheck_url,
            estado_registro=EstadoRegistro.PENDIENTE.value
        )
        db.add(postulante)
        
    db.commit()
    return {"success": True, "mensaje": "Datos guardados correctamente", "id_postulante": postulante.id}
