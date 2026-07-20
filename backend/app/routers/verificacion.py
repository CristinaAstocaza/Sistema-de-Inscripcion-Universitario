from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import uuid

from app.database import get_db
from app.config import settings
from app.schemas.verificacion import (
    IniciarVerificacionRequest,
    IniciarVerificacionResponse,
    EvaluarVerificacionRequest,
    EvaluarVerificacionResponse,
    SubirFotoRequest,
    VerificacionBiometricaRequest
)
import cloudinary
import cloudinary.uploader
import google.generativeai as genai
import json
import base64

cloudinary.config(
    cloud_name=settings.cloudinary_cloud_name,
    api_key=settings.cloudinary_api_key,
    api_secret=settings.cloudinary_api_secret,
    secure=True
)
from app.models.verificacion import SesionVerificacion, EstadoVerificacion
from app.services.identidad_service import IdentidadService

router = APIRouter(prefix="/api/verificacion", tags=["Verificacion SISFOH"])
identidad_service = IdentidadService()

# Configurar Gemini
genai.configure(api_key=settings.google_api_key)

@router.post("/iniciar", response_model=IniciarVerificacionResponse)
async def iniciar_verificacion(req: IniciarVerificacionRequest, db: Session = Depends(get_db)):
    # Crear una nueva sesión limpia para biometría, ignorando el estado anterior para permitir reintentos
    dni_value = req.dni if req.dni else "00000000"
    nueva_sesion = SesionVerificacion(
        dni=dni_value,
        datos_normalizados={},
        cuestionario_generado=[],
        preguntas_mostradas=[],
        intentos=0,
        fecha_expiracion=datetime.utcnow() + timedelta(seconds=90),
        estado=EstadoVerificacion.pendiente
    )
    db.add(nueva_sesion)
    db.commit()
    
    return IniciarVerificacionResponse(
        id_sesion=nueva_sesion.id_sesion,
        expira_en_segundos=90,
        preguntas=[],
        mensaje=None
    )


@router.post("/evaluar/{id_sesion}", response_model=EvaluarVerificacionResponse)
def evaluar_verificacion(id_sesion: uuid.UUID, req: EvaluarVerificacionRequest, db: Session = Depends(get_db)):
    sesion = db.query(SesionVerificacion).filter_by(id_sesion=id_sesion).first()
    if not sesion:
        raise HTTPException(status_code=404, detail="Sesión no encontrada.")
        
    if datetime.utcnow() > sesion.fecha_expiracion:
        sesion.intentos += 1
        # Fallo por tiempo
        if sesion.intentos >= 5:
            sesion.estado = EstadoVerificacion.en_revision
        else:
            sesion.estado = EstadoVerificacion.rechazado
        db.commit()
        return EvaluarVerificacionResponse(
            aprobado=False, puntaje=0, intentos=sesion.intentos,
            mensaje_especial="El tiempo para responder el cuestionario ha expirado." if sesion.estado != EstadoVerificacion.en_revision else "Estamos verificando la consistencia de tus datos con las entidades públicas. Puedes continuar con el cuestionario mientras se completa la sincronización manual."
        )

    # Evaluar respuestas
    aprobado = identidad_service.evaluar_cuestionario([r.dict() for r in req.respuestas], sesion.cuestionario_generado)
    
    sesion.intentos += 1
    
    if aprobado:
        if sesion.estado == EstadoVerificacion.en_revision:
            # Shadow blocking: aunque acierte 5/5, se queda en revisión.
            db.commit()
            return EvaluarVerificacionResponse(
                aprobado=False, puntaje=5, intentos=sesion.intentos,
                mensaje_especial="Estamos verificando la consistencia de tus datos con las entidades públicas. Puedes continuar con el cuestionario mientras se completa la sincronización manual."
            )
        else:
            sesion.estado = EstadoVerificacion.aprobado
            db.commit()
            return EvaluarVerificacionResponse(
                aprobado=True, puntaje=5, intentos=sesion.intentos
            )
    else:
        if sesion.intentos >= 5:
            sesion.estado = EstadoVerificacion.en_revision
        else:
            sesion.estado = EstadoVerificacion.rechazado
            
        db.commit()
        
        mensaje = None
        if sesion.estado == EstadoVerificacion.en_revision:
            mensaje = "Estamos verificando la consistencia de tus datos con las entidades públicas. Puedes continuar con el cuestionario mientras se completa la sincronización manual."
            
        return EvaluarVerificacionResponse(
            aprobado=False, puntaje=0, intentos=sesion.intentos, # En un sistema real podrías retornar el puntaje real, aquí devolvemos 0 por simplicidad
            mensaje_especial=mensaje
        )



@router.get("/estado/{id_sesion}")
async def obtener_estado_sesion(id_sesion: str, db: Session = Depends(get_db)):
    try:
        sesion_uuid = uuid.UUID(id_sesion)
    except ValueError:
        raise HTTPException(status_code=400, detail="Formato de id_sesion inválido.")
        
    sesion = db.query(SesionVerificacion).filter_by(id_sesion=sesion_uuid).first()
    if not sesion:
        raise HTTPException(status_code=404, detail="Sesión no encontrada.")
        
    return {
        "estado": sesion.estado.value,
        "datos_extraidos": sesion.datos_normalizados if sesion.estado.value == "aprobado" else {}
    }

@router.post("/subir-foto")
async def analizar_biometria(req: VerificacionBiometricaRequest, db: Session = Depends(get_db)):
    sesion = db.query(SesionVerificacion).filter_by(id_sesion=req.id_sesion).first()
    if not sesion:
        raise HTTPException(status_code=404, detail="Sesión no encontrada.")
        
    try:
        # Extraer base64 limpiando los prefijos "data:image/jpeg;base64," si existen
        def limpiar_base64(b64_str):
            if "," in b64_str:
                return b64_str.split(",")[1]
            return b64_str
            
        selfie_bytes = base64.b64decode(limpiar_base64(req.selfie_base64))
        dni_bytes = base64.b64decode(limpiar_base64(req.dni_base64))
        dni_frontal_bytes = base64.b64decode(limpiar_base64(req.dni_frontal_base64))
        
        # Cambiar el estado a PROCESANDO_IA de inmediato
        sesion.estado = EstadoVerificacion.procesando_ia
        db.commit()
        
        # Preparar modelo Gemini
        model = genai.GenerativeModel('gemini-3.1-flash-lite')
        prompt = """Eres un sistema de verificación de identidad biométrica ULTRA-ESTRICTO para matrícula universitaria oficial. Tu ÚNICA misión es detectar si las 3 fotos son válidas para confirmar la identidad de una persona. Aplica TOLERANCIA CERO a cualquier evasión.

=== FOTO 1: SELFIE FRONTAL ===
RECHAZAR si cualquiera de estos puntos no se cumple:
✗ El rostro NO está completamente visible de frente (frente, cejas, ojos, nariz, boca, mentón).
✗ Hay algo cubriendo cualquier parte de la cara: mano, mascarilla, bufanda, gorra, lentes de sol, objeto o sombra.
✗ La persona mira hacia un lado o está de perfil.
✗ Hay más de una persona en la foto.
✗ El rostro está borroso, muy oscuro o con poca luz.
✗ La foto fue tomada a una pantalla o es una imagen impresa.

=== FOTO 2: PERSONA SOSTENIENDO SU DNI ===
RECHAZAR si cualquiera de estos puntos no se cumple:
✗ El rostro NO está completamente descubierto y visible (mismas reglas que Foto 1 — CUALQUIER parte del rostro cubierta = RECHAZAR).
✗ El DNI que sostiene NO es visible en su totalidad o está tapado a medias por dedos, manos u objetos.
✗ El DNI está completamente oculto detrás de la cara, mano u otro objeto.
✗ No se puede distinguir que el objeto que sostiene sea un DNI peruano (por silueta, colores o formato).
✗ La foto fue tomada a una pantalla.
IMPORTANTE: El texto del DNI en esta foto puede ser borroso — eso es aceptable. Lo que NO es aceptable es que el DNI o el rostro estén tapados parcial o totalmente.

=== FOTO 3: DNI SOLO (FRONTAL) ===
RECHAZAR si cualquiera de estos puntos no se cumple:
✗ No es la cara frontal de un DNI peruano.
✗ El número de DNI NO es legible (8 dígitos claramente visibles).
✗ Los nombres y apellidos NO son legibles.
✗ Algún dedo, objeto o sombra tapa el número de DNI, nombres o foto del DNI.
✗ El documento está borroso o tomado desde un ángulo que distorsiona los datos.
✗ La foto fue tomada a una pantalla o es una fotocopia.
Extraer con precisión: número de DNI, nombres, apellidos, sexo, fecha de nacimiento y estado civil.

=== VERIFICACIÓN DE IDENTIDAD ===
✗ Si la persona de Foto 1 y Foto 2 claramente no son la misma: RECHAZAR.
✗ Si el rostro en Fotos 1 y 2 claramente no coincide con la foto del DNI en Foto 3: RECHAZAR.

Responde ÚNICAMENTE con un JSON válido, sin markdown ni texto adicional:
{
  "resultado": "APROBADO" o "RECHAZADO",
  "motivo": "Explicación específica en español: qué foto falló y por qué, o confirmación de éxito.",
  "datos_extraidos": {
    "dni": "Número de 8 dígitos extraído del DNI",
    "nombres": "Nombres tal como aparecen en el DNI",
    "apellido_paterno": "Apellido paterno",
    "apellido_materno": "Apellido materno",
    "sexo": "M o F",
    "fecha_nacimiento": "YYYY-MM-DD",
    "estado_civil": "soltero o casado o viudo o divorciado"
  }
}"""

        image_parts = [
            {"mime_type": "image/jpeg", "data": selfie_bytes},
            {"mime_type": "image/jpeg", "data": dni_bytes},
            {"mime_type": "image/jpeg", "data": dni_frontal_bytes}
        ]
        
        response = model.generate_content([prompt, image_parts[0], image_parts[1], image_parts[2]])
        respuesta_texto = response.text.strip()
        
        # Limpiar markdown de la respuesta si gemini no hizo caso
        if respuesta_texto.startswith("```json"):
            respuesta_texto = respuesta_texto[7:]
        if respuesta_texto.endswith("```"):
            respuesta_texto = respuesta_texto[:-3]
            
        respuesta_json = json.loads(respuesta_texto.strip())
        
        if respuesta_json.get("resultado") == "APROBADO":
            datos_extraidos = respuesta_json.get("datos_extraidos", {})
            dni_extraido = datos_extraidos.get("dni", "")
            
            # Validación cruzada
            if str(dni_extraido).strip() != str(req.dni).strip():
                sesion.estado = EstadoVerificacion.rechazado
                db.commit()
                return {"resultado": "RECHAZADO", "motivo": "El número de documento no coincide con el DNI físico capturado."}

            sesion.datos_normalizados = datos_extraidos

            # Subir imágenes a Cloudinary como respaldo usando el parámetro folder
            folder_path = f"matriculas_biometria/{req.dni}"
            
            cloudinary.uploader.upload(req.selfie_base64, public_id="selfie", folder=folder_path, overwrite=True)
            res_dni = cloudinary.uploader.upload(req.dni_base64, public_id="dni_con_rostro", folder=folder_path, overwrite=True)
            cloudinary.uploader.upload(req.dni_frontal_base64, public_id="dni_frontal", folder=folder_path, overwrite=True)
            
            sesion.estado = EstadoVerificacion.aprobado
            sesion.foto_url = res_dni.get('secure_url')
            db.commit()
            
            return {"resultado": "APROBADO", "motivo": respuesta_json.get("motivo", "Éxito")}
        else:
            sesion.estado = EstadoVerificacion.rechazado
            db.commit()
            return {"resultado": "RECHAZADO", "motivo": respuesta_json.get("motivo", "Inconsistencia detectada")}
            
    except Exception as e:
        import traceback
        with open("traceback_debug.txt", "w") as f_dbg:
            traceback.print_exc(file=f_dbg)
        print("Error en análisis biométrico:", str(e))
        try:
            db.rollback()
        except:
            pass
        # También marcar como rechazado o pendiente para que el polling de la UI no se quede colgado eternamente
        sesion.estado = EstadoVerificacion.rechazado
        db.commit()
        return {"resultado": "RECHAZADO", "motivo": f"La IA no pudo procesar la solicitud: {str(e)}"}

@router.get("/interfaz-movil")
async def interfaz_movil():
    html_content = """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>UNICA - Verificación Biométrica</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        body { background-color: #f8fafc; color: #0f172a; font-family: sans-serif; margin: 0; }
        .video-container { 
            position: relative; 
            width: 100%; 
            max-width: 450px; 
            aspect-ratio: 3 / 4; 
            background-color: #000; 
            border-radius: 1.5rem; 
            overflow: hidden; 
            box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);
            margin: 0 auto;
        }
        video, img { width: 100%; height: 100%; object-fit: cover; }
        .mirrored { transform: scaleX(-1); }
        .hidden { display: none !important; }
    </style>
</head>
<body class="flex flex-col min-h-screen">
    <header class="bg-blue-900 text-white p-6 text-center shadow-lg rounded-b-3xl mb-4">
        <h1 class="text-2xl font-black tracking-wider">UNICA - ADMISIÓN</h1>
        <p class="text-sm text-blue-200 mt-1 font-semibold uppercase tracking-widest">Sistema Oficial de Identidad</p>
    </header>
    
    <main class="flex-1 p-4 flex flex-col items-center justify-start text-center w-full max-w-lg mx-auto">
        <!-- Pantalla de inicio -->
        <div id="step-0" class="w-full bg-white p-8 rounded-3xl shadow-xl border border-gray-100">
            <div class="bg-blue-50 p-6 rounded-full inline-block mb-6 shadow-inner">
                <svg class="w-16 h-16 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"></path></svg>
            </div>
            <h2 class="text-2xl font-bold text-gray-800 mb-3">Captura Oficial</h2>
            <p class="text-gray-600 text-sm mb-8 px-2">Verificación en 3 pasos con Inteligencia Artificial. Ten tu <b>DNI original</b> en mano antes de comenzar.</p>
            <button onclick="startStep(1)" class="w-full py-5 bg-blue-600 hover:bg-blue-700 active:bg-blue-800 text-white rounded-2xl font-bold text-xl shadow-lg transition">Iniciar Proceso</button>
        </div>

        <!-- Pantalla de Captura -->
        <div id="capture-ui" class="w-full hidden flex flex-col items-center">
            <div class="mb-6 w-full text-center bg-white p-4 rounded-2xl shadow-sm border border-gray-100">
                <h2 id="step-title" class="text-2xl font-extrabold text-blue-900 mb-2">Paso 1 de 3</h2>
                <p id="step-desc" class="text-sm font-medium text-gray-600">Tómate un selfie claro mirando a la cámara.</p>
            </div>
            
            <div class="video-container relative">
                <!-- Se agregó webkit-playsinline y se llama explícitamente a video.play() en JS -->
                <video id="video" autoplay playsinline webkit-playsinline muted class="mirrored"></video>
                <canvas id="canvas" class="hidden"></canvas>
                <img id="preview" class="hidden mirrored">
                
                <!-- Guía DNI -->
                <div id="dni-guide" class="hidden absolute inset-0 border-4 border-dashed border-yellow-400 m-8 rounded-2xl pointer-events-none flex items-center justify-center p-4 bg-black/20">
                    <span id="dni-guide-text" class="bg-yellow-400 text-yellow-950 text-sm font-bold px-4 py-2 rounded-xl shadow-xl">Coloca tu DNI aquí</span>
                </div>
            </div>

            <div class="mt-8 w-full" id="btn-group-capture">
                <button id="btn-capture" onclick="takePhoto()" class="w-full py-5 bg-blue-600 active:bg-blue-800 text-white rounded-2xl font-bold text-xl flex justify-center items-center gap-3 shadow-[0_8px_30px_rgb(37,99,235,0.3)] transition transform active:scale-95">
                    <svg class="w-7 h-7" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 9a2 2 0 012-2h.93a2 2 0 001.664-.89l.812-1.22A2 2 0 0110.07 4h3.86a2 2 0 011.664.89l.812 1.22A2 2 0 0018.07 7H19a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V9z"></path></svg>
                    Capturar
                </button>
            </div>
            
            <div class="mt-8 flex gap-4 w-full hidden" id="btn-group-confirm">
                <button onclick="retakePhoto()" class="flex-1 py-5 bg-gray-200 text-gray-800 rounded-2xl font-bold text-lg active:bg-gray-300">Retomar</button>
                <button id="btn-next" onclick="nextStep()" class="flex-[2] py-5 bg-green-500 text-white rounded-2xl font-bold text-xl shadow-lg active:bg-green-600">Siguiente</button>
            </div>
        </div>

        <!-- Loading -->
        <div id="step-loading" class="w-full hidden bg-white p-10 rounded-3xl shadow-xl mt-4">
            <svg class="animate-spin h-20 w-20 text-blue-600 mx-auto mb-6" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            <h2 class="text-2xl font-bold text-gray-800">Evaluando...</h2>
            <p class="text-gray-500 text-sm mt-3 font-medium">Validando seguridad con IA.<br>Por favor, espera unos segundos.</p>
        </div>

        <!-- Success/Error -->
        <div id="step-result" class="w-full hidden bg-white p-10 rounded-3xl shadow-xl mt-4 border border-gray-100">
            <div id="result-icon-success" class="hidden bg-green-100 p-6 rounded-full inline-block mb-6 shadow-inner">
                <svg class="w-20 h-20 text-green-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path></svg>
            </div>
            <div id="result-icon-error" class="hidden bg-red-100 p-6 rounded-full inline-block mb-6 shadow-inner">
                <svg class="w-20 h-20 text-red-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path></svg>
            </div>
            
            <h2 id="result-title" class="text-3xl font-black mb-4"></h2>
            <p id="result-msg" class="text-gray-600 mb-10 font-medium"></p>
            <button id="btn-retry-full" onclick="location.reload()" class="w-full hidden py-5 bg-gray-900 active:bg-gray-800 text-white rounded-2xl font-bold text-xl shadow-lg">Intentar otra vez</button>
        </div>
    </main>

    <script>
        const urlParams = new URLSearchParams(window.location.search);
        const sesionId = urlParams.get('sesion');
        const dni = urlParams.get('dni');

        if (!sesionId) {
            document.body.innerHTML = "<div class='p-10 text-center'><h2 class='text-2xl font-bold text-red-600'>Enlace Inválido</h2><p class='mt-2 text-gray-600'>Sesión no encontrada.</p></div>";
        }

        let currentStep = 0;
        const photos = { selfie: null, dni_rostro: null, dni_frontal: null };
        let stream = null;
        
        const video = document.getElementById('video');
        const canvas = document.getElementById('canvas');
        const preview = document.getElementById('preview');

        async function startCamera(facingModeStr) {
            if (stream) {
                stream.getTracks().forEach(t => t.stop());
                stream = null;
            }
            try {
                stream = await navigator.mediaDevices.getUserMedia({ 
                    video: { facingMode: facingModeStr, width: {ideal: 1280}, height: {ideal: 720} } 
                });
                
                // ASIGNACIÓN INMEDIATA DEL STREAM AL VIDEO
                video.srcObject = stream;
                
                // PLAY EXPLÍCITO (Fundamental en Safari/iOS para que no se quede negro)
                try {
                    await video.play();
                } catch(e) {
                    console.log("Auto-play prevented", e);
                }
            } catch (e) {
                alert("Error de cámara: " + e.message);
            }
        }

        function stopCamera() {
            if (stream) { stream.getTracks().forEach(t => t.stop()); stream = null; }
        }

        async function startStep(stepNum) {
            currentStep = stepNum;
            document.getElementById('step-0').classList.add('hidden');
            document.getElementById('capture-ui').classList.remove('hidden');
            
            document.getElementById('preview').classList.add('hidden');
            document.getElementById('video').classList.remove('hidden');
            document.getElementById('btn-group-capture').classList.remove('hidden');
            document.getElementById('btn-group-confirm').classList.add('hidden');

            const title = document.getElementById('step-title');
            const desc = document.getElementById('step-desc');
            const guide = document.getElementById('dni-guide');
            const guideText = document.getElementById('dni-guide-text');
            const btnNext = document.getElementById('btn-next');

            if (stepNum === 1) {
                title.innerText = "Selfie";
                desc.innerText = "Mirando fijamente, sin gorra ni lentes oscuros.";
                guide.classList.add('hidden');
                video.classList.add('mirrored');
                preview.classList.add('mirrored');
                btnNext.innerText = "Confirmar";
                await startCamera('user');
            } else if (stepNum === 2) {
                title.innerText = "DNI al lado del Rostro";
                desc.innerText = "Sostén tu DNI. Asegúrate de que el documento no tape tu cara.";
                guide.className = 'absolute inset-0 border-4 border-dashed border-yellow-400 m-8 rounded-2xl pointer-events-none flex items-center justify-center p-4 bg-black/20';
                guide.classList.remove('hidden');
                guideText.innerText = "Encuadra tu DNI aquí";
                video.classList.add('mirrored');
                preview.classList.add('mirrored');
                btnNext.innerText = "Confirmar";
                await startCamera('user');
            } else if (stepNum === 3) {
                title.innerText = "DNI de Cerca";
                desc.innerText = "Coloca el DNI en una mesa y enfócalo con la cámara trasera.";
                guide.className = 'absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 w-[85%] aspect-[1.58/1] border-4 border-dashed border-yellow-400 rounded-xl pointer-events-none flex items-center justify-center bg-black/20';
                guide.classList.remove('hidden');
                guideText.innerText = "Documento completo";
                video.classList.remove('mirrored');
                preview.classList.remove('mirrored');
                btnNext.innerText = "Enviar para Análisis";
                
                await startCamera('environment');
            }
        }

        function takePhoto() {
            canvas.width = video.videoWidth;
            canvas.height = video.videoHeight;
            const ctx = canvas.getContext('2d');
            
            if (currentStep === 1 || currentStep === 2) {
                ctx.translate(canvas.width, 0);
                ctx.scale(-1, 1);
            }
            ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
            
            const dataUrl = canvas.toDataURL('image/jpeg', 0.8);
            preview.src = dataUrl;
            
            if (currentStep === 1) photos.selfie = dataUrl;
            if (currentStep === 2) photos.dni_rostro = dataUrl;
            if (currentStep === 3) photos.dni_frontal = dataUrl;

            document.getElementById('video').classList.add('hidden');
            document.getElementById('preview').classList.remove('hidden');
            document.getElementById('btn-group-capture').classList.add('hidden');
            document.getElementById('btn-group-confirm').classList.remove('hidden');
            document.getElementById('dni-guide').classList.add('hidden');
        }

        function retakePhoto() {
            startStep(currentStep); 
        }

        function nextStep() {
            if (currentStep === 1) startStep(2);
            else if (currentStep === 2) startStep(3);
            else if (currentStep === 3) sendToBackend();
        }

        async function sendToBackend() {
            stopCamera();
            document.getElementById('capture-ui').classList.add('hidden');
            document.getElementById('step-loading').classList.remove('hidden');

            try {
                const res = await fetch('/api/verificacion/subir-foto', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        id_sesion: sesionId,
                        dni: dni,
                        selfie_base64: photos.selfie,
                        dni_base64: photos.dni_rostro,
                        dni_frontal_base64: photos.dni_frontal
                    })
                });
                
                const data = await res.json();
                document.getElementById('step-loading').classList.add('hidden');
                document.getElementById('step-result').classList.remove('hidden');

                if (data.resultado === 'APROBADO') {
                    document.getElementById('result-icon-success').classList.remove('hidden');
                    document.getElementById('result-title').innerText = "¡Verificado!";
                    document.getElementById('result-title').classList.add('text-green-600');
                    document.getElementById('result-msg').innerText = "Tu identidad ha sido aprobada exitosamente. Continúa en tu laptop.";
                } else {
                    document.getElementById('result-icon-error').classList.remove('hidden');
                    document.getElementById('result-title').innerText = "Rechazado";
                    document.getElementById('result-title').classList.add('text-red-600');
                    document.getElementById('result-msg').innerText = data.motivo || "Hubo un problema de verificación.";
                    document.getElementById('btn-retry-full').classList.remove('hidden');
                }
            } catch (err) {
                document.getElementById('step-loading').classList.add('hidden');
                document.getElementById('step-result').classList.remove('hidden');
                document.getElementById('result-icon-error').classList.remove('hidden');
                document.getElementById('result-title').innerText = "Error";
                document.getElementById('result-title').classList.add('text-red-600');
                document.getElementById('result-msg').innerText = "No se pudo enviar. " + err.message;
                document.getElementById('btn-retry-full').classList.remove('hidden');
            }
        }
    </script>
</body>
</html>
"""
    return HTMLResponse(content=html_content, status_code=200)
