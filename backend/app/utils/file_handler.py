import os
import uuid
import cloudinary
import cloudinary.uploader
from pathlib import Path
from fastapi import UploadFile, HTTPException, status
import io
from PIL import Image
from app.config import settings
from app.models.postulante import Postulante

# Configuración de Cloudinary extraída del entorno
cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME", ""),
    api_key=os.getenv("CLOUDINARY_API_KEY", ""),
    api_secret=os.getenv("CLOUDINARY_API_SECRET", ""),
    secure=True
)

# Tipos MIME permitidos
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/jpg",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}

MAX_FILE_SIZE_MB = 50
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

async def save_upload_file(
    file: UploadFile,
    postulante_nro_documento: str,
    tipo_documento: str,
) -> tuple[str, str]:
    """
    Guarda un archivo subido a Cloudinary de forma asíncrona.
    Retorna (nombre_original_limpio, url_segura_cloudinary).
    """
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Tipo de archivo no permitido: {file.content_type}. Use PDF, JPG o PNG.",
        )

    content = await file.read()
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"El archivo excede el límite de {MAX_FILE_SIZE_MB}MB.",
        )

    extension = Path(file.filename).suffix.lower()
    unique_name = f"{tipo_documento}_{uuid.uuid4().hex[:8]}"

    # Determinar resource_type para Cloudinary (usamos 'image' para PDFs para permitir preview)
    resource_type = "image" if file.content_type == "application/pdf" else "auto"

    # Compresión de imágenes
    if file.content_type.startswith("image/"):
        try:
            img = Image.open(io.BytesIO(content))
            # Convertir a RGB si es PNG con transparencia para guardar como JPEG o para asegurar compatibilidad
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")
            
            output = io.BytesIO()
            # Guardamos optimizando y reduciendo calidad para que baje considerablemente de los 21MB
            img.save(output, format="JPEG", quality=75, optimize=True)
            content = output.getvalue()
            # Actualizamos resource_type a image
            resource_type = "image"
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al comprimir la imagen: {str(e)}"
            )

    try:
        # Usamos asyncio.to_thread si queremos evitar bloquear, pero para simplicidad 
        # y compatibilidad directa en un awaitable delegamos al pool de hilos:
        import asyncio
        loop = asyncio.get_running_loop()
        
        print(f"=== REVISIÓN DE RUTA CLOUDINARY ===")
        print(f"Subiendo archivo a la carpeta: matriculas_biometria/{postulante_nro_documento}/")
        
        def upload_to_cloudinary():
            return cloudinary.uploader.upload(
                content,
                folder=f"matriculas_biometria/{postulante_nro_documento}",
                public_id=unique_name,
                resource_type=resource_type,
                overwrite=True
            )
            
        result = await loop.run_in_executor(None, upload_to_cloudinary)
        url_segura = result.get("secure_url")
        nombre_original = file.filename
        return nombre_original, url_segura

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al subir a Cloudinary: {str(e)}"
        )


def get_file_path(ruta_relativa: str) -> Path:
    """Retorna la ruta absoluta de un archivo."""
    return Path(settings.uploads_dir) / ruta_relativa
