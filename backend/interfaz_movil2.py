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
        body { background-color: #f3f4f6; color: #1f2937; font-family: sans-serif; margin: 0; }
        #video-container { position: relative; width: 100%; height: 60vh; background: #000; border-radius: 1rem; overflow: hidden; box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1); }
        video, img { width: 100%; height: 100%; object-fit: cover; }
        .mirrored { transform: scaleX(-1); }
        .hidden { display: none !important; }
        header { background-color: #1e3a8a; color: white; }
    </style>
</head>
<body class="flex flex-col min-h-screen">
    <header class="p-5 text-center shadow-md">
        <h1 class="text-xl font-bold tracking-wide uppercase">UNICA - Admisión</h1>
        <p class="text-sm opacity-80 mt-1">Control de Identidad Oficial</p>
    </header>
    
    <main class="flex-1 p-4 flex flex-col items-center justify-start text-center w-full max-w-lg mx-auto mt-4">
        <!-- Pantalla de inicio -->
        <div id="step-0" class="w-full bg-white p-6 rounded-2xl shadow-lg border border-gray-100 animate-fade-in">
            <div class="bg-blue-100 p-6 rounded-full inline-block mb-4">
                <svg class="w-14 h-14 text-blue-700" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"></path></svg>
            </div>
            <h2 class="text-2xl font-bold text-gray-800 mb-2">Captura Biométrica</h2>
            <p class="text-gray-600 text-sm mb-6 px-2">Este proceso verificará tu identidad utilizando Inteligencia Artificial. Necesitas tener a la mano tu <b>DNI original</b>.</p>
            
            <div class="text-left bg-gray-50 p-4 rounded-xl mb-8 border border-gray-100">
                <h3 class="font-semibold text-gray-700 text-sm mb-2">Instrucciones:</h3>
                <ul class="text-xs text-gray-600 space-y-2 list-disc pl-4">
                    <li>Paso 1: Tómate un selfie.</li>
                    <li>Paso 2: Tómate una foto sosteniendo tu DNI cerca de tu rostro.</li>
                    <li>Paso 3: Toma una foto clara solo de tu DNI (se usará la cámara trasera).</li>
                </ul>
            </div>
            
            <button onclick="startStep(1)" class="w-full py-4 bg-blue-700 hover:bg-blue-800 text-white rounded-xl font-bold text-lg shadow-lg transition">Iniciar Verificación</button>
        </div>

        <!-- Pantalla de Captura -->
        <div id="capture-ui" class="w-full hidden flex flex-col h-full">
            <div class="mb-4">
                <h2 id="step-title" class="text-xl font-bold text-blue-800 mb-1">Paso 1 de 3</h2>
                <p id="step-desc" class="text-sm text-gray-600">Tómate un selfie claro mirando a la cámara.</p>
            </div>
            
            <div id="video-container">
                <video id="video" autoplay playsinline muted class="mirrored"></video>
                <canvas id="canvas" class="hidden"></canvas>
                <img id="preview" class="hidden mirrored">
                
                <!-- Guía DNI -->
                <div id="dni-guide" class="hidden absolute inset-0 border-4 border-dashed border-white/60 m-6 rounded-xl pointer-events-none flex items-end justify-center p-4 shadow-[0_0_0_9999px_rgba(0,0,0,0.5)]">
                    <span id="dni-guide-text" class="bg-blue-600 text-white text-xs font-bold px-3 py-1.5 rounded-lg shadow-lg">Coloca tu DNI aquí</span>
                </div>
            </div>

            <div class="mt-6 w-full" id="btn-group-capture">
                <button id="btn-capture" onclick="takePhoto()" class="w-full py-4 bg-blue-700 text-white rounded-xl font-bold text-lg flex justify-center items-center gap-2 shadow-lg active:scale-95 transition">
                    <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 9a2 2 0 012-2h.93a2 2 0 001.664-.89l.812-1.22A2 2 0 0110.07 4h3.86a2 2 0 011.664.89l.812 1.22A2 2 0 0018.07 7H19a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V9z"></path></svg>
                    Capturar Foto
                </button>
            </div>
            
            <div class="mt-6 flex gap-3 w-full hidden" id="btn-group-confirm">
                <button onclick="retakePhoto()" class="flex-1 py-4 bg-gray-200 text-gray-800 rounded-xl font-bold text-lg">Retomar</button>
                <button id="btn-next" onclick="nextStep()" class="flex-1 py-4 bg-green-600 text-white rounded-xl font-bold text-lg shadow-lg">Continuar</button>
            </div>
        </div>

        <!-- Loading -->
        <div id="step-loading" class="w-full hidden bg-white p-8 rounded-2xl shadow-lg mt-10">
            <svg class="animate-spin h-16 w-16 text-blue-600 mx-auto mb-6" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            <h2 class="text-2xl font-bold text-gray-800">Analizando Imágenes</h2>
            <p class="text-gray-500 text-sm mt-2">La Inteligencia Artificial está procesando tus fotos. Por favor, no cierres esta pantalla.</p>
        </div>

        <!-- Success/Error -->
        <div id="step-result" class="w-full hidden bg-white p-8 rounded-2xl shadow-lg mt-10">
            <div id="result-icon-success" class="hidden bg-green-100 p-6 rounded-full inline-block mb-4">
                <svg class="w-16 h-16 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path></svg>
            </div>
            <div id="result-icon-error" class="hidden bg-red-100 p-6 rounded-full inline-block mb-4">
                <svg class="w-16 h-16 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path></svg>
            </div>
            
            <h2 id="result-title" class="text-2xl font-bold mb-2"></h2>
            <p id="result-msg" class="text-gray-600 mb-8"></p>
            <button id="btn-retry-full" onclick="location.reload()" class="w-full hidden py-4 bg-gray-800 text-white rounded-xl font-bold text-lg">Intentar nuevamente</button>
        </div>
    </main>

    <script>
        const urlParams = new URLSearchParams(window.location.search);
        const sesionId = urlParams.get('sesion');
        const dni = urlParams.get('dni');

        if (!sesionId) {
            document.body.innerHTML = "<div class='p-10 text-center'><h2 class='text-2xl font-bold text-red-600'>Enlace Inválido</h2><p class='mt-2 text-gray-600'>Este código QR no es válido o la sesión expiró.</p></div>";
        }

        let currentStep = 0;
        const photos = { selfie: null, dni_rostro: null, dni_frontal: null };
        let stream = null;
        
        const video = document.getElementById('video');
        const canvas = document.getElementById('canvas');
        const preview = document.getElementById('preview');

        async function startCamera(facingMode) {
            if (stream) {
                stream.getTracks().forEach(t => t.stop());
                stream = null;
            }
            try {
                // Si recibe 'environment' pero como objeto { exact: "environment" }, se respeta
                stream = await navigator.mediaDevices.getUserMedia({ 
                    video: { facingMode: facingMode, width: {ideal: 1280}, height: {ideal: 720} } 
                });
                video.srcObject = stream;
            } catch (e) {
                // fallback en caso de error con exact
                try {
                    stream = await navigator.mediaDevices.getUserMedia({ 
                        video: { facingMode: "environment", width: {ideal: 1280}, height: {ideal: 720} } 
                    });
                    video.srcObject = stream;
                } catch (err) {
                    alert("Error accediendo a la cámara: " + err.message + ". Intenta copiar el enlace en Safari o Chrome nativo.");
                }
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
                title.innerText = "Paso 1: Selfie";
                desc.innerText = "Tómate una foto clara mirando fijamente a la cámara, sin lentes ni gorra.";
                guide.classList.add('hidden');
                video.classList.add('mirrored');
                preview.classList.add('mirrored');
                btnNext.innerText = "Continuar";
                await startCamera('user');
            } else if (stepNum === 2) {
                title.innerText = "Paso 2: Selfie + DNI";
                desc.innerText = "Sostén tu DNI al lado de tu rostro. Asegúrate de que el documento no tape tu cara y los datos sean visibles.";
                guide.classList.remove('hidden');
                guideText.innerText = "DNI visible junto al rostro";
                video.classList.add('mirrored');
                preview.classList.add('mirrored');
                btnNext.innerText = "Continuar";
                await startCamera('user');
            } else if (stepNum === 3) {
                title.innerText = "Paso 3: DNI Frontal";
                desc.innerText = "Coloca el DNI sobre una superficie y enfócalo usando la cámara trasera de tu celular.";
                guide.classList.remove('hidden');
                guideText.innerText = "Encuadra tu DNI aquí";
                video.classList.remove('mirrored');
                preview.classList.remove('mirrored');
                btnNext.innerText = "Finalizar y Enviar";
                
                await startCamera({ exact: "environment" });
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
                    document.getElementById('result-title').innerText = "¡Validación Exitosa!";
                    document.getElementById('result-title').classList.add('text-green-700');
                    document.getElementById('result-msg').innerText = "Tu identidad ha sido verificada correctamente. Ya puedes regresar a tu computadora para continuar el proceso.";
                } else {
                    document.getElementById('result-icon-error').classList.remove('hidden');
                    document.getElementById('result-title').innerText = "Verificación Rechazada";
                    document.getElementById('result-title').classList.add('text-red-700');
                    document.getElementById('result-msg').innerText = data.motivo || "Hubo un problema verificando tu identidad.";
                    document.getElementById('btn-retry-full').classList.remove('hidden');
                }
            } catch (err) {
                document.getElementById('step-loading').classList.add('hidden');
                document.getElementById('step-result').classList.remove('hidden');
                document.getElementById('result-icon-error').classList.remove('hidden');
                document.getElementById('result-title').innerText = "Error de Red";
                document.getElementById('result-title').classList.add('text-red-700');
                document.getElementById('result-msg').innerText = "No se pudo contactar con el servidor. " + err.message;
                document.getElementById('btn-retry-full').classList.remove('hidden');
            }
        }
    </script>
</body>
</html>
"""
    return HTMLResponse(content=html_content, status_code=200)
