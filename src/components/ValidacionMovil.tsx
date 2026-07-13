import React, { useState, useEffect, useRef } from 'react';
import { Camera, CheckCircle, Loader2, AlertTriangle, Shield, CreditCard, UserCheck, RefreshCw } from 'lucide-react';
import toast, { Toaster } from 'react-hot-toast';

export default function ValidacionMovil() {
  const [sesionId, setSesionId] = useState<string | null>(null);
  const [dni, setDni] = useState<string>('');
  const [step, setStep] = useState(0); 
  const [selfie, setSelfie] = useState<string | null>(null);
  const [dniConRostro, setDniConRostro] = useState<string | null>(null);
  const [dniFrontal, setDniFrontal] = useState<string | null>(null);
  const [resultado, setResultado] = useState<{ aprobado: boolean; motivo: string } | null>(null);
  
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const id = params.get('sesion');
    const paramDni = params.get('dni');
    if (id) setSesionId(id);
    if (paramDni) setDni(paramDni);
  }, []);

  const encenderCamara = async (facingMode: 'user' | 'environment' = 'user') => {
    apagarCamara();
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ 
        video: { facingMode, width: { ideal: 1280 }, height: { ideal: 720 } } 
      });
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        streamRef.current = stream;
      }
    } catch (err) {
      console.error("Acceso denegado a la cámara:", err);
      toast.error("Por favor, permite el acceso a la cámara para continuar.");
    }
  };

  const apagarCamara = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
      streamRef.current = null;
    }
  };

  const capturarFotografia = (): string | null => {
    if (videoRef.current) {
      const canvas = document.createElement('canvas');
      canvas.width = videoRef.current.videoWidth;
      canvas.height = videoRef.current.videoHeight;
      const ctx = canvas.getContext('2d');
      if (ctx) {
        // Only flip if using front camera (step 1 and 2 usually)
        if (step === 1 || step === 2) {
          ctx.translate(canvas.width, 0);
          ctx.scale(-1, 1);
        }
        ctx.drawImage(videoRef.current, 0, 0, canvas.width, canvas.height);
        return canvas.toDataURL('image/jpeg', 0.8);
      }
    }
    return null;
  };

  useEffect(() => {
    if (step === 1 || step === 2) {
      encenderCamara('user');
    } else if (step === 3) {
      encenderCamara('environment');
    } else {
      apagarCamara();
    }
    return () => apagarCamara();
  }, [step]);

  const enviarABackend = async () => {
    setStep(4); // Loading
    const apiUrl = import.meta.env.VITE_API_URL || 'http://192.168.18.234:8000';
    try {
      const res = await fetch(`${apiUrl}/api/verificacion/subir-foto`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          id_sesion: sesionId,
          dni: dni,
          selfie_base64: selfie,
          dni_base64: dniConRostro,
          dni_frontal_base64: dniFrontal
        })
      });
      
      const data = await res.json();
      setResultado({
        aprobado: data.resultado === 'APROBADO',
        motivo: data.motivo
      });
      setStep(5);
    } catch (e: any) {
      setResultado({
        aprobado: false,
        motivo: "Error de conexión con el servidor. Revisa tu internet."
      });
      setStep(5);
    }
  };

  if (!sesionId) {
    return (
      <div className="flex h-screen items-center justify-center bg-gray-50 p-6 text-center">
        <div>
          <AlertTriangle className="h-12 w-12 text-yellow-500 mx-auto mb-4" />
          <h2 className="text-xl font-bold">Enlace inválido</h2>
          <p className="text-gray-500 mt-2">No se encontró una sesión activa. Vuelve a escanear el código QR desde tu laptop.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col min-h-screen bg-gray-900 text-white selection:bg-indigo-500/30 font-sans">
      <Toaster />
      
      <header className="bg-gray-800 p-4 shadow-md flex items-center justify-center gap-2 border-b border-gray-700">
        <Shield className="h-6 w-6 text-indigo-400" />
        <h1 className="text-lg font-semibold tracking-wide">Validación Móvil</h1>
      </header>

      <main className="flex-1 flex flex-col p-4 relative max-w-md mx-auto w-full">
        {step === 0 && (
          <div className="flex-1 flex flex-col justify-center items-center text-center space-y-6 animate-fade-in py-10">
            <div className="bg-indigo-900/40 p-4 rounded-full">
              <Camera className="h-16 w-16 text-indigo-400" />
            </div>
            <h2 className="text-2xl font-bold">Captura de Identidad</h2>
            <p className="text-gray-300 text-sm max-w-[280px]">
              Tomaremos 3 fotos para verificar tu identidad mediante Inteligencia Artificial. Necesitarás tener tu DNI físico a la mano.
            </p>
            <button
              onClick={() => setStep(1)}
              className="mt-8 w-full py-4 bg-indigo-600 hover:bg-indigo-700 rounded-xl font-bold text-lg shadow-lg shadow-indigo-600/30 transition active:scale-95"
            >
              Comenzar
            </button>
          </div>
        )}

        {(step === 1 || step === 2 || step === 3) && (
          <div className="flex flex-col h-full animate-fade-in">
            <div className="mb-4 text-center">
              <h2 className="text-xl font-bold text-indigo-300">
                Paso {step} de 3
              </h2>
              <p className="text-sm text-gray-300 mt-1">
                {step === 1 && "Tómate un selfie claro mirando a la cámara."}
                {step === 2 && "Sostén tu DNI junto a tu rostro."}
                {step === 3 && "Toma una foto de frente solo a tu DNI."}
              </p>
            </div>

            <div className="flex-1 relative rounded-2xl overflow-hidden bg-black border-2 border-gray-700 shadow-inner">
              {step === 1 && selfie && <img src={selfie} className="w-full h-full object-cover transform -scale-x-100" />}
              {step === 2 && dniConRostro && <img src={dniConRostro} className="w-full h-full object-cover transform -scale-x-100" />}
              {step === 3 && dniFrontal && <img src={dniFrontal} className="w-full h-full object-cover" />}
              
              {((step === 1 && !selfie) || (step === 2 && !dniConRostro) || (step === 3 && !dniFrontal)) && (
                <video ref={videoRef} autoPlay playsInline muted className={`w-full h-full object-cover ${step !== 3 ? 'transform -scale-x-100' : ''}`} />
              )}

              {/* Overlays / Guides */}
              {step === 2 && !dniConRostro && (
                <div className="absolute inset-0 border-2 border-dashed border-white/50 m-8 rounded-xl pointer-events-none flex items-end justify-start p-4">
                  <span className="text-white/70 text-xs font-bold bg-black/50 px-2 py-1 rounded">Zona del DNI</span>
                </div>
              )}
            </div>

            <div className="mt-6 flex flex-col gap-3">
              {step === 1 && (
                <>
                  {!selfie ? (
                    <button onClick={() => setSelfie(capturarFotografia())} className="w-full py-4 bg-indigo-600 hover:bg-indigo-700 rounded-xl font-bold flex justify-center items-center gap-2">
                      <Camera className="h-5 w-5" /> Capturar Selfie
                    </button>
                  ) : (
                    <div className="flex gap-3">
                      <button onClick={() => setSelfie(null)} className="flex-1 py-4 bg-gray-700 rounded-xl font-semibold">Retomar</button>
                      <button onClick={() => setStep(2)} className="flex-1 py-4 bg-indigo-600 rounded-xl font-bold">Siguiente</button>
                    </div>
                  )}
                </>
              )}
              {step === 2 && (
                <>
                  {!dniConRostro ? (
                    <button onClick={() => setDniConRostro(capturarFotografia())} className="w-full py-4 bg-indigo-600 hover:bg-indigo-700 rounded-xl font-bold flex justify-center items-center gap-2">
                      <Camera className="h-5 w-5" /> Capturar Selfie + DNI
                    </button>
                  ) : (
                    <div className="flex gap-3">
                      <button onClick={() => setDniConRostro(null)} className="flex-1 py-4 bg-gray-700 rounded-xl font-semibold">Retomar</button>
                      <button onClick={() => setStep(3)} className="flex-1 py-4 bg-indigo-600 rounded-xl font-bold">Siguiente</button>
                    </div>
                  )}
                </>
              )}
              {step === 3 && (
                <>
                  {!dniFrontal ? (
                    <button onClick={() => setDniFrontal(capturarFotografia())} className="w-full py-4 bg-indigo-600 hover:bg-indigo-700 rounded-xl font-bold flex justify-center items-center gap-2">
                      <Camera className="h-5 w-5" /> Capturar DNI
                    </button>
                  ) : (
                    <div className="flex gap-3">
                      <button onClick={() => setDniFrontal(null)} className="flex-1 py-4 bg-gray-700 rounded-xl font-semibold">Retomar</button>
                      <button onClick={enviarABackend} className="flex-1 py-4 bg-green-600 hover:bg-green-700 rounded-xl font-bold">Enviar Fotos</button>
                    </div>
                  )}
                </>
              )}
            </div>
          </div>
        )}

        {step === 4 && (
          <div className="flex-1 flex flex-col items-center justify-center text-center space-y-6 animate-fade-in">
            <Loader2 className="h-16 w-16 text-indigo-400 animate-spin" />
            <div>
              <h3 className="text-2xl font-bold">Analizando...</h3>
              <p className="text-gray-400 mt-2">No cierres esta pantalla. Enviando imágenes a la IA.</p>
            </div>
          </div>
        )}

        {step === 5 && resultado && (
          <div className="flex-1 flex flex-col items-center justify-center text-center space-y-6 animate-fade-in">
            {resultado.aprobado ? (
              <>
                <div className="bg-green-900/40 p-6 rounded-full">
                  <CheckCircle className="h-20 w-20 text-green-400" />
                </div>
                <h3 className="text-2xl font-bold text-green-400">¡Imágenes Enviadas!</h3>
                <p className="text-gray-300 px-4">El proceso ha concluido en este dispositivo. Puedes revisar tu laptop para continuar.</p>
              </>
            ) : (
              <>
                <div className="bg-red-900/40 p-6 rounded-full">
                  <AlertTriangle className="h-20 w-20 text-red-400" />
                </div>
                <h3 className="text-2xl font-bold text-red-400">Error en Verificación</h3>
                <p className="text-gray-300 px-4">{resultado.motivo}</p>
                <button onClick={() => {
                  setSelfie(null); setDniConRostro(null); setDniFrontal(null); setStep(1);
                }} className="mt-6 w-full py-4 bg-gray-700 hover:bg-gray-600 rounded-xl font-bold">
                  Intentar de nuevo
                </button>
              </>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
