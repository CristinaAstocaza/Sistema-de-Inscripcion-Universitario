import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Shield, AlertTriangle, CheckCircle, RefreshCw, Lock, Loader2, Smartphone } from 'lucide-react';
import toast from 'react-hot-toast';
import { QRCodeSVG } from 'qrcode.react';

interface MatriculaPaso1Props {
  isOpen: boolean;
  dniInicial: string;
  onSuccess: (dniValidado: string, datosExtraidos?: any) => void;
  onClose: () => void;
}

// CONSTANTE PARA LA RED LOCAL
const hostname = typeof window !== 'undefined' ? window.location.hostname : 'localhost';
const LOCAL_IP = import.meta.env.VITE_LOCAL_IP || (hostname === 'localhost' ? '192.168.18.234' : hostname);

export default function MatriculaPaso1({ isOpen, dniInicial, onSuccess, onClose }: MatriculaPaso1Props) {
  const [dni, setDni] = useState(dniInicial || '');
  const [loading, setLoading] = useState(false);
  
  // 0: Inicio, 1: Mostrar QR (Esperando), 2: Procesando IA, 3: Aprobado, 4: Rechazado
  const [step, setStep] = useState(0); 
  const [sesionId, setSesionId] = useState<string | null>(null);
  const [motivoRechazo, setMotivoRechazo] = useState("");

  const pollingIntervalRef = useRef<number | null>(null);

  // Detener polling
  const detenerPolling = useCallback(() => {
    if (pollingIntervalRef.current) {
      clearInterval(pollingIntervalRef.current);
      pollingIntervalRef.current = null;
    }
  }, []);

  // Limpieza al desmontar
  useEffect(() => {
    return detenerPolling;
  }, [detenerPolling]);

  // Cerrar modal
  useEffect(() => {
    if (!isOpen) {
      setDni(dniInicial || '');
      setStep(0);
      setSesionId(null);
      setMotivoRechazo("");
      detenerPolling();
    }
  }, [isOpen, dniInicial, detenerPolling]);

  // Manejar el polling cuando se tiene un ID de sesión
  useEffect(() => {
    if (sesionId && (step === 1 || step === 2 || step === 4)) {
      detenerPolling();
      
      const checkStatus = async () => {
        const apiUrl = import.meta.env.VITE_API_URL || `http://${LOCAL_IP}:8000`;
        try {
          const res = await fetch(`${apiUrl}/api/verificacion/estado/${sesionId}`);
          if (res.ok) {
            const data = await res.json();
            const estado = data.estado;
            
            if (estado === 'procesando_ia' && step !== 2) {
              setStep(2);
            } else if (estado === 'aprobado') {
              setStep(3);
              toast.success("¡Identidad verificada exitosamente!");
              setTimeout(() => onSuccess(dni, data.datos_extraidos), 2000);
            } else if (estado === 'rechazado') {
              if (step !== 4) {
                setMotivoRechazo(data.motivo || "La verificación falló o las imágenes no son válidas.");
                setStep(4);
              }
            }
          }
        } catch (e) {
          console.error("Error en polling", e);
        }
      };

      pollingIntervalRef.current = window.setInterval(checkStatus, 3000);
    }

    return () => detenerPolling();
  }, [sesionId, step, dni, onSuccess]);

  const iniciarProceso = async () => {
    setLoading(true);
    try {
      const apiUrl = import.meta.env.VITE_API_URL || `http://${LOCAL_IP}:8000`;
      const res = await fetch(`${apiUrl}/api/verificacion/iniciar`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ dni })
      });
      if (!res.ok) throw new Error("Error al iniciar la verificación");
      const data = await res.json();
      setSesionId(data.id_sesion);
      setStep(1); // Pasamos a mostrar el QR
    } catch (e: any) {
      toast.error(e.message || "Error desconocido");
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  const urlMovil = `http://${LOCAL_IP}:8000/api/verificacion/interfaz-movil?dni=${dni}&sesion=${sesionId}`;

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 overflow-y-auto">
      <div className="w-full max-w-2xl bg-white rounded-xl shadow-2xl border border-gray-100 font-sans relative overflow-hidden my-8">
        
        {/* Botón Cerrar */}
        {(step === 0 || step === 1 || step === 4) && (
          <button onClick={onClose} className="absolute top-4 right-4 text-gray-400 hover:text-gray-700">
            <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        )}

        <div className="p-6">
          <div className="flex items-center gap-3 border-b border-gray-100 pb-4 mb-6 mt-4">
            <Shield className="h-8 w-8 text-indigo-600" />
            <div>
              <h2 className="text-xl font-bold text-gray-800">Validación Biométrica Omnicanal</h2>
              <p className="text-sm text-gray-500">Usa tu celular para una mejor captura fotográfica</p>
            </div>
          </div>

          {/* PASO 0: Inicio */}
          {step === 0 && (
            <div className="space-y-6 animate-fade-in">
              <div className="bg-indigo-50 border border-indigo-100 rounded-lg p-4 flex gap-3 text-indigo-900 text-sm">
                <Lock className="h-5 w-5 flex-shrink-0 text-indigo-600 mt-0.5" />
                <p>Control de Identidad Digital: Para garantizar la transparencia del proceso de admisión, el sistema generará un acceso seguro temporal para su dispositivo móvil para verificar la autenticidad de sus documentos de identidad.</p>
              </div>

              <div className="space-y-2">
                <label className="block text-sm font-medium text-gray-700">Documento Nacional de Identidad (DNI)</label>
                <input
                  type="text" maxLength={8} value={dni}
                  readOnly={!!dniInicial}
                  onChange={(e) => setDni(e.target.value.replace(/\D/g, ''))}
                  placeholder="Escriba los 8 dígitos"
                  className={`w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none transition text-lg tracking-wider ${dniInicial ? 'bg-gray-100 text-gray-600' : ''}`}
                />
              </div>

              <button
                onClick={iniciarProceso} disabled={dni.length !== 8 || loading}
                className="w-full py-3 bg-indigo-600 hover:bg-indigo-700 disabled:bg-gray-300 text-white font-semibold rounded-lg transition shadow-sm flex items-center justify-center gap-2"
              >
                {loading ? <RefreshCw className="h-5 w-5 animate-spin" /> : "Generar Código QR"}
              </button>
            </div>
          )}

          {/* PASO 1: Mostrar QR (Esperando móvil) */}
          {step === 1 && (
            <div className="space-y-6 animate-fade-in text-center py-6">
              <div className="bg-blue-50 border border-blue-200 text-blue-800 p-4 rounded-lg flex items-start justify-center gap-3 text-left">
                <Smartphone className="h-6 w-6 flex-shrink-0 text-blue-600" />
                <p className="text-sm font-medium">Abre la cámara de tu celular y escanea este código QR para continuar con la captura fotográfica.</p>
              </div>

              <div className="flex justify-center my-8">
                <div className="p-4 bg-white border-2 border-indigo-100 rounded-2xl shadow-sm inline-block flex flex-col items-center max-w-sm">
                  <QRCodeSVG value={urlMovil} size={200} level="H" />
                </div>
              </div>

              <div className="flex items-center justify-center gap-2 text-gray-500">
                <RefreshCw className="h-4 w-4 animate-spin" />
                <span className="text-sm">Esperando conexión desde tu celular...</span>
              </div>
            </div>
          )}

          {/* PASO 2: Loading AI */}
          {step === 2 && (
            <div className="py-12 space-y-6 text-center animate-fade-in">
              <Loader2 className="h-16 w-16 text-indigo-600 animate-spin mx-auto" />
              <div>
                <h3 className="text-xl font-bold text-gray-900">Analizando Imágenes con IA...</h3>
                <p className="text-gray-500 max-w-sm mx-auto mt-2">Hemos recibido las fotos desde tu celular. Nuestra IA está validando tu identidad. Esto tomará unos segundos...</p>
              </div>
            </div>
          )}

          {/* PASO 3: Aprobado */}
          {step === 3 && (
            <div className="text-center py-12 space-y-6 animate-fade-in">
              <div className="mx-auto flex items-center justify-center h-20 w-20 rounded-full bg-green-100">
                <CheckCircle className="h-12 w-12 text-green-600" />
              </div>
              <h3 className="text-2xl font-bold text-gray-900">¡Validación Exitosa!</h3>
              <p className="text-gray-600 max-w-sm mx-auto">Tu identidad ha sido verificada correctamente.</p>
              <div className="flex justify-center mt-6">
                <RefreshCw className="h-6 w-6 text-green-600 animate-spin" />
              </div>
            </div>
          )}

          {/* PASO 4: Rechazado */}
          {step === 4 && (
            <div className="text-center py-8 space-y-4 animate-fade-in">
              <div className="mx-auto flex items-center justify-center h-16 w-16 rounded-full bg-red-100">
                <AlertTriangle className="h-8 w-8 text-red-600" />
              </div>
              <h3 className="text-xl font-bold text-gray-900">Verificación Rechazada</h3>
              <p className="text-red-600 max-w-sm mx-auto p-3 bg-red-50 rounded-lg border border-red-100 text-sm">
                {motivoRechazo}
              </p>
              
              <div className="flex justify-center mt-6">
                <div className="p-3 bg-white border-2 border-indigo-100 rounded-2xl shadow-sm inline-block flex flex-col items-center max-w-sm">
                  <QRCodeSVG value={urlMovil} size={160} level="H" />
                </div>
              </div>
              
              <div className="flex items-center justify-center gap-2 text-gray-500 mt-4">
                <RefreshCw className="h-4 w-4 animate-spin" />
                <span className="text-sm font-medium">Esperando nuevo intento desde tu celular...</span>
              </div>
            </div>
          )}

        </div>
      </div>
    </div>
  );
}
