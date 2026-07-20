
@router.get("/interfaz-movil")
async def interfaz_movil():
    html_content = """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>Validación Biométrica</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        body { background-color: #111827; color: white; font-family: sans-serif; margin: 0; }
        #video-container { position: relative; width: 100%; max-width: 400px; height: 300px; margin: 0 auto; background: black; border-radius: 1rem; overflow: hidden; }
        video, img { width: 100%; height: 100%; object-fit: cover; }
        .mirrored { transform: scaleX(-1); }
        .hidden { display: none !important; }
    </style>
</head>
<body class="flex flex-col min-h-screen">
    <header class="bg-gray-800 p-4 text-center border-b border-gray-700">
        <h1 class="text-lg font-bold text-indigo-400">Validación Móvil</h1>
    </header>
    
    <main class="flex-1 p-4 flex flex-col items-center justify-center text-center w-full max-w-md mx-auto">
        <!-- Pantalla de inicio -->
        <div id="step-0" class="w-full">
            <div class="bg-indigo-900/40 p-6 rounded-full inline-block mb-4">
                <svg class="w-12 h-12 text-indigo-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 9a2 2 0 012-2h.93a2 2 0 001.664-.89l.812-1.22A2 2 0 0110.07 4h3.86a2 2 0 011.664.89l.812 1.22A2 2 0 0018.07 7H19a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V9z"></path><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 13a3 3 0 11-6 0 3 3 0 016 0z"></path></svg>
            </div>
            <h2 class="text-2xl font-bold mb-2">Captura de Identidad</h2>
            <p class="text-gray-400 text-sm mb-8">Tomaremos 3 fotos para verificar tu identidad con IA. Ten tu DNI físico a la mano.</p>
            <button onclick="startStep(1)" class="w-full py-4 bg-indigo-600 hover:bg-indigo-700 rounded-xl font-bold text-lg">Comenzar</button>
        </div>

        <!-- Pantalla de Captura -->
        <div id="capture-ui" class="w-full hidden">
            <h2 id="step-title" class="text-xl font-bold text-indigo-300 mb-1">Paso 1 de 3</h2>
            <p id="step-desc" class="text-sm text-gray-400 mb-6">Tómate un selfie claro mirando a la cámara.</p>
            
            <div id="video-container">
                <video id="video" autoplay playsinline muted class="mirrored"></video>
                <canvas id="canvas" class="hidden"></canvas>
                <img id="preview" class="hidden mirrored">
                <div id="dni-guide" class="hidden absolute inset-0 border-2 border-dashed border-white/50 m-4 rounded pointer-events-none flex items-end p-2">
                    <span class="bg-black/60 text-xs px-2 py-1 rounded">Zona del DNI</span>
                </div>
            </div>

            <div class="mt-6 flex gap-3 w-full" id="btn-group-capture">
                <button id="btn-capture" onclick="takePhoto()" class="flex-1 py-4 bg-indigo-600 rounded-xl font-bold flex justify-center items-center gap-2">
                    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 9a2 2 0 012-2h.93a2 2 0 001.664-.89l.812-1.22A2 2 0 0110.07 4h3.86a2 2 0 011.664.89l.812 1.22A2 2 0 0018.07 7H19a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V9z"></path></svg>
                    Capturar
                </button>
            </div>
            <div class="mt-6 flex gap-3 w-full hidden" id="btn-group-confirm">
                <button onclick="retakePhoto()" class="flex-1 py-4 bg-gray-700 rounded-xl font-bold">Retomar</button>
                <button id="btn-next" onclick="nextStep()" class="flex-1 py-4 bg-green-600 rounded-xl font-bold">Siguiente</button>
            </div>
        </div>

        <!-- Loading -->
        <div id="step-loading" class="w-full hidden">
            <svg class="animate-spin h-16 w-16 text-indigo-500 mx-auto mb-4" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            <h2 class="text-xl font-bold">Analizando...</h2>
            <p class="text-gray-400 text-sm mt-2">Enviando imágenes a la IA. No cierres esta ventana.</p>
        </div>

        <!-- Success/Error -->
        <div id="step-result" class="w-full hidden">
            <div id="result-icon-success" class="hidden bg-green-900/40 p-6 rounded-full inline-block mb-4">
                <svg class="w-16 h-16 text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path></svg>
            </div>
            <div id="result-icon-error" class="hidden bg-red-900/40 p-6 rounded-full inline-block mb-4">
                <svg class="w-16 h-16 text-red-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path></svg>
            </div>
            
            <h2 id="result-title" class="text-2xl font-bold mb-2"></h2>
            <p id="result-msg" class="text-gray-300 mb-6"></p>
            <button id="btn-retry-full" onclick="location.reload()" class="w-full hidden py-4 bg-gray-700 hover:bg-gray-600 rounded-xl font-bold">Intentar de nuevo</button>
        </div>
    </main>

    <script>
        const urlParams = new URLSearchParams(window.location.search);
        const sesionId = urlParams.get('sesion');
        const dni = urlParams.get('dni');

        if (!sesionId) {
            document.body.innerHTML = "<h2 class='text-center mt-10 text-red-400'>Enlace inválido o expirado.</h2>";
        }

        let currentStep = 0;
        const photos = { selfie: null, dni_rostro: null, dni_frontal: null };
        let stream = null;
        
        const video = document.getElementById('video');
        const canvas = document.getElementById('canvas');
        const preview = document.getElementById('preview');

        async function startCamera(facingMode = 'user') {
            if (stream) stream.getTracks().forEach(t => t.stop());
            try {
                stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode, width: {ideal: 1280}, height: {ideal: 720} } });
                video.srcObject = stream;
            } catch (e) {
                alert("Error accediendo a la cámara: " + e.message + ". Intenta copiar el enlace en Safari/Chrome nativo.");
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
            const btnNext = document.getElementById('btn-next');

            if (stepNum === 1) {
                title.innerText = "Paso 1 de 3";
                desc.innerText = "Tómate un selfie claro mirando a la cámara.";
                guide.classList.add('hidden');
                video.classList.add('mirrored');
                preview.classList.add('mirrored');
                btnNext.innerText = "Siguiente";
                await startCamera('user');
            } else if (stepNum === 2) {
                title.innerText = "Paso 2 de 3";
                desc.innerText = "Sostén tu DNI físico al lado de tu rostro.";
                guide.classList.remove('hidden');
                video.classList.add('mirrored');
                preview.classList.add('mirrored');
                btnNext.innerText = "Siguiente";
                await startCamera('user');
            } else if (stepNum === 3) {
                title.innerText = "Paso 3 de 3";
                desc.innerText = "Toma una foto de frente solo a tu DNI.";
                guide.classList.add('hidden');
                video.classList.remove('mirrored');
                preview.classList.remove('mirrored');
                btnNext.innerText = "Enviar Fotos";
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
                // Postear directo a la misma API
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
                    document.getElementById('result-title').innerText = "¡Validación Exitosa!";
                    document.getElementById('result-title').classList.add('text-green-400');
                    document.getElementById('result-msg').innerText = "Puedes regresar a la pantalla de tu computadora para continuar.";
                } else {
                    document.getElementById('result-icon-error').classList.remove('hidden');
                    document.getElementById('result-title').innerText = "Verificación Rechazada";
                    document.getElementById('result-title').classList.add('text-red-400');
                    document.getElementById('result-msg').innerText = data.motivo || "Hubo un problema verificando tu identidad.";
                    document.getElementById('btn-retry-full').classList.remove('hidden');
                }
            } catch (err) {
                document.getElementById('step-loading').classList.add('hidden');
                document.getElementById('step-result').classList.remove('hidden');
                document.getElementById('result-icon-error').classList.remove('hidden');
                document.getElementById('result-title').innerText = "Error de Conexión";
                document.getElementById('result-title').classList.add('text-red-400');
                document.getElementById('result-msg').innerText = "No se pudo contactar con el servidor. " + err.message;
                document.getElementById('btn-retry-full').classList.remove('hidden');
            }
        }
    </script>
</body>
</html>
"""
    return HTMLResponse(content=html_content, status_code=200)
