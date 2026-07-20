import { useState } from 'react'
import { toast } from 'react-hot-toast'
import type { FormData } from '../App'
import { verificarEstadoDocumentos, solicitarCodigoVerificacion, validarCodigoVerificacion, fetchPostulantePorDocumento, type EstadoVerificacionOut } from '../api'

interface VerificationPageProps {
  form: FormData
  paymentValidated?: boolean // Make optional since we don't use it directly now
  onBack: () => void
  onSuccess: (data: any) => void
}

export default function VerificationPage({ form, onBack, onSuccess }: VerificationPageProps) {
  const [verificationCode, setVerificationCode] = useState('')
  const [dniValue, setDniValue] = useState(form.nroDocumento || '')
  const [emailValue, setEmailValue] = useState(form.correo || '')
  const [isChecking, setIsChecking] = useState(false)
  const [isRequestingOtp, setIsRequestingOtp] = useState(false)
  const [isValidatingOtp, setIsValidatingOtp] = useState(false)
  const [otpSent, setOtpSent] = useState(false)
  
  const [estadoData, setEstadoData] = useState<EstadoVerificacionOut | null>(null)

  const handleConsultar = async () => {
    if (!dniValue) {
      toast.error('Por favor, ingresa un número de DNI válido.')
      return
    }

    setIsChecking(true)
    setEstadoData(null)
    setOtpSent(false)
    
    try {
      const data = await verificarEstadoDocumentos(dniValue)
      setEstadoData(data)
    } catch (error: any) {
      toast.error(error.message || 'Error al consultar el estado de los documentos')
    } finally {
      setIsChecking(false)
    }
  }

  const handleSolicitarOtp = async () => {
    if (!dniValue) return
    setIsRequestingOtp(true)
    try {
      const res = await solicitarCodigoVerificacion(dniValue)
      if (res.success) {
        toast.success(res.mensaje || 'Código enviado')
        setEmailValue(res.correo_enmascarado)
        setOtpSent(true)
      }
    } catch (error: any) {
      toast.error(error.message || 'Error al solicitar código')
    } finally {
      setIsRequestingOtp(false)
    }
  }

  const handleValidarOtp = async () => {
    if (!verificationCode) {
      toast.error('Ingresa el código que recibiste en tu correo')
      return
    }
    setIsValidatingOtp(true)
    try {
      const res = await validarCodigoVerificacion(dniValue, verificationCode)
      if (res.success) {
        const postulanteData = await fetchPostulantePorDocumento(dniValue)
        toast.success(res.mensaje || 'Código válido. Ahora puedes editar tu información.')
        onSuccess(postulanteData)
      }
    } catch (error: any) {
      toast.error(error.message || 'Código incorrecto')
    } finally {
      setIsValidatingOtp(false)
    }
  }

  const isObservado = estadoData?.estado_global === 'observado'
  const isAprobado = estadoData?.estado_global === 'validado'

  return (
    <section className="space-y-8">
      <div className="rounded-3xl bg-white p-8 shadow-xl shadow-slate-300/30 ring-1 ring-slate-200">
        <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm uppercase tracking-[0.24em] text-slate-500">Revisión de estado</p>
            <h2 className="text-3xl font-semibold text-slate-900">Consulta si tu trámite está validado</h2>
          </div>
          <div className="rounded-3xl bg-slate-50 px-4 py-3 text-sm text-slate-600">
            Página de consulta
          </div>
        </div>

        <div className="grid gap-6 lg:grid-cols-[1.2fr_0.8fr]">
          <div className="space-y-6">
            <div className="rounded-3xl border border-slate-200 bg-slate-50 p-6">
              <p className="text-sm font-medium text-slate-600">Ingresa tu DNI para saber si tu postulación tiene observaciones</p>
              <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-center">
                <input
                  type="text"
                  value={dniValue}
                  onChange={(e) => setDniValue(e.target.value)}
                  placeholder="Documento de identidad"
                  className="w-full rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm text-slate-900 outline-none focus:border-sky-500 focus:ring-2 focus:ring-sky-200"
                />
                <button
                  type="button"
                  onClick={handleConsultar}
                  disabled={isChecking}
                  className="rounded-2xl bg-emerald-600 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-emerald-500/15 transition hover:bg-emerald-700 disabled:opacity-70 disabled:cursor-not-allowed"
                >
                  {isChecking ? 'Consultando...' : 'Consultar estado'}
                </button>
              </div>
            </div>

            <div className={`transition-opacity duration-300 ${otpSent ? 'opacity-100' : 'opacity-50 pointer-events-none'}`}>
              <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
                <p className="text-sm font-medium text-slate-600">Código de verificación</p>
                <p className="mt-2 text-sm text-slate-500">Ingresa el código enviado a tu correo para acceder a editar tus datos.</p>
                <div className="mt-4 space-y-3">
                  <input
                    type="text"
                    value={verificationCode}
                    onChange={(event) => setVerificationCode(event.target.value)}
                    placeholder="Código de 6 dígitos"
                    maxLength={6}
                    className="w-full rounded-2xl border border-slate-300 bg-slate-50 px-4 py-3 text-sm tracking-widest font-semibold text-slate-900 outline-none focus:border-sky-500 focus:ring-2 focus:ring-sky-200"
                  />
                  <button
                    type="button"
                    onClick={handleValidarOtp}
                    disabled={isValidatingOtp || !verificationCode}
                    className="inline-flex w-full items-center justify-center rounded-2xl bg-sky-600 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-sky-500/15 transition hover:bg-sky-700 disabled:opacity-70"
                  >
                    {isValidatingOtp ? 'Validando...' : 'Ingresar con código'}
                  </button>
                </div>
              </div>
            </div>

            {estadoData && (
              <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
                <div className="flex items-center justify-between gap-4">
                  <div>
                    <p className="text-sm font-semibold uppercase tracking-[0.24em] text-slate-500">Resultado</p>
                    <h3 className="mt-2 text-xl font-semibold text-slate-900">
                      {isAprobado 
                        ? 'Sin observaciones detectadas' 
                        : isObservado 
                          ? 'Observación en archivos enviados'
                          : 'Revisión en curso'}
                    </h3>
                  </div>
                  <div className={`rounded-2xl px-4 py-2 text-sm font-semibold ${isAprobado ? 'bg-emerald-100 text-emerald-700' : isObservado ? 'bg-amber-100 text-amber-800' : 'bg-slate-100 text-slate-700'}`}>
                    {isAprobado ? 'Validado' : isObservado ? 'Requiere atención' : 'Pendiente'}
                  </div>
                </div>

                <div className="mt-6 space-y-4 text-sm text-slate-600">
                  {isAprobado ? (
                    <p>
                      Tu solicitud está en buen camino. De manera visual vemos que el pago y los archivos adjuntos no presentan observaciones inmediatas.
                    </p>
                  ) : isObservado ? (
                    <p>
                      Existe alguna inconsistencia en los archivos cargados. Por favor, revisa las observaciones especificadas:
                    </p>
                  ) : (
                    <p>
                      Tus documentos han sido recibidos pero aún no terminamos de verificarlos. Por favor, vuelve a revisar más tarde.
                    </p>
                  )}

                  {isObservado && estadoData.observaciones.length > 0 && (
                    <ul className="space-y-2">
                      {estadoData.observaciones.map((obs, idx) => (
                        <li key={idx} className="flex items-start gap-2">
                          <span className="mt-1 h-2.5 w-2.5 rounded-full bg-amber-500" />
                          <span><b>{obs.tipo_documento}:</b> {obs.observacion}</span>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            )}
          </div>

          <div className="space-y-6">
            <div className="rounded-3xl border border-slate-200 bg-slate-50 p-6">
              <p className="text-sm uppercase tracking-[0.24em] text-slate-500">Acción recomendada</p>
              <div className="mt-4 space-y-4 text-sm text-slate-700">
                <p>
                  {isAprobado || (!estadoData) 
                    ? 'Si todo se muestra correcto, puedes continuar o volver más tarde.' 
                    : isObservado 
                      ? 'Si existe una observación, solicita un código de verificación a tu correo para editar tu información.'
                      : 'Espera a que un administrador valide tus documentos.'}
                </p>
                <div className="rounded-3xl bg-white p-4 shadow-sm">
                  <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Correo de contacto</p>
                  <input 
                    type="text" 
                    value={emailValue} 
                    readOnly
                    placeholder="correo no revelado"
                    className="mt-1 w-full bg-transparent text-sm font-semibold text-slate-900 outline-none" 
                  />
                </div>
              </div>
            </div>

            {isObservado && (
              <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
                <p className="text-sm font-semibold text-slate-900">Verificación por correo</p>
                <p className="mt-2 text-sm text-slate-600">
                  Recibirás un código para volver a ingresar y editar tu información si encuentras observaciones.
                </p>
                <button
                  type="button"
                  onClick={handleSolicitarOtp}
                  disabled={isRequestingOtp || otpSent}
                  className="mt-5 inline-flex w-full items-center justify-center rounded-2xl bg-sky-600 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-sky-500/10 transition hover:bg-sky-700 disabled:opacity-70 disabled:cursor-not-allowed"
                >
                  {isRequestingOtp ? 'Enviando...' : otpSent ? 'Código enviado' : 'Solicitar código de verificación'}
                </button>
              </div>
            )}

            <button
              type="button"
              onClick={onBack}
              className="inline-flex w-full items-center justify-center rounded-2xl border border-slate-200 bg-white px-5 py-3 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
            >
              Volver a la inscripción
            </button>
          </div>
        </div>
      </div>
    </section>
  )
}
