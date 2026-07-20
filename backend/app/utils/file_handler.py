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

    # PDFs se suben como "raw" para que Cloudinary los sirva de forma pública sin autenticación.
    # Imágenes se suben como "image" (auto comprimidas).
    is_pdf = file.content_type == "application/pdf"
    resource_type = "raw" if is_pdf else "auto"

    # Compresión de imágenes (solo para no-PDFs)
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
                overwrite=True,
                access_mode="public"   # Forzar acceso público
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

import base64

async def save_base64_image(base64_str: str, postulante_nro_documento: str, tipo_documento: str) -> str:
    """Guarda una imagen en base64 en Cloudinary de forma asíncrona y devuelve la URL segura."""
    # Eliminar prefijo de base64 si existe (data:image/png;base64,...)
    if "," in base64_str:
        base64_str = base64_str.split(",")[1]
    
    content = base64.b64decode(base64_str)
    unique_name = f"{tipo_documento}_{uuid.uuid4().hex[:8]}"

    import asyncio
    loop = asyncio.get_running_loop()
    
    def upload_to_cloudinary():
        return cloudinary.uploader.upload(
            content,
            folder=f"matriculas_biometria/{postulante_nro_documento}",
            public_id=unique_name,
            resource_type="image",
            overwrite=True
        )
        
    try:
        result = await loop.run_in_executor(None, upload_to_cloudinary)
        return result.get("secure_url")
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al subir imagen base64 a Cloudinary: {str(e)}"
        )

def delete_from_cloudinary(url: str):
    """Elimina un archivo de Cloudinary basándose en su URL."""
    if not url or "cloudinary.com" not in url:
        return
    try:
        # Detectar si es raw (PDF) o image
        if "/raw/upload/" in url:
            resource_type = "raw"
            parts = url.split("/raw/upload/")
        else:
            resource_type = "image"
            parts = url.split("/upload/")

        if len(parts) > 1:
            path_with_version = parts[1]
            path_parts = path_with_version.split("/")
            if path_parts[0].startswith("v") and path_parts[0][1:].isdigit():
                public_id_with_ext = "/".join(path_parts[1:])
            else:
                public_id_with_ext = "/".join(path_parts)
            
            # Para raw, conservar la extensión en el public_id
            if resource_type == "raw":
                public_id = public_id_with_ext  # raw necesita extensión
            else:
                public_id = public_id_with_ext.rsplit(".", 1)[0]
            
            cloudinary.uploader.destroy(public_id, resource_type=resource_type)
    except Exception as e:
        print(f"Error al eliminar de Cloudinary {url}: {e}")