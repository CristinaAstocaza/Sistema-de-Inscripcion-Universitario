import { useState } from 'react'
import type { FormData } from '../App'

interface VerificationPageProps {
  form: FormData
  paymentValidated: boolean
  onBack: () => void
}

export default function VerificationPage({ form, paymentValidated, onBack }: VerificationPageProps) {
  const [verificationCode, setVerificationCode] = useState('')
  const dniValue = form.nroDocumento || ''
  const emailValue = form.correo || ''

  return (
    <section className="space-y-8">
      <div className="rounded-3xl bg-white p-8 shadow-xl shadow-slate-300/30 ring-1 ring-slate-200">
        <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm uppercase tracking-[0.24em] text-slate-500">Revisión de estado</p>
            <h2 className="text-3xl font-semibold text-slate-900">Consulta si tu trámite está validado</h2>
          </div>
          <div className="rounded-3xl bg-slate-50 px-4 py-3 text-sm text-slate-600">
            Página de diseño: solo vista de consulta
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
                  readOnly
                  placeholder="Documento de identidad"
                  className="w-full rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm text-slate-900 outline-none focus:border-sky-500 focus:ring-2 focus:ring-sky-200"
                />
                <button
                  type="button"
                  className="rounded-2xl bg-emerald-600 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-emerald-500/15 transition hover:bg-emerald-700"
                >
                  Consultar estado
                </button>
              </div>
            </div>

            <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
              <p className="text-sm font-medium text-slate-600">Código de verificación</p>
              <p className="mt-2 text-sm text-slate-500">Ingresa el código enviado a tu correo para acceder a editar tus datos.</p>
              <div className="mt-4 space-y-3">
                <input
                  type="text"
                  value={verificationCode}
                  onChange={(event) => setVerificationCode(event.target.value)}
                  placeholder="Código recibido"
                  className="w-full rounded-2xl border border-slate-300 bg-slate-50 px-4 py-3 text-sm text-slate-900 outline-none focus:border-sky-500 focus:ring-2 focus:ring-sky-200"
                />
                <button
                  type="button"
                  className="inline-flex w-full items-center justify-center rounded-2xl bg-sky-600 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-sky-500/15 transition hover:bg-sky-700"
                >
                  Ingresar con código
                </button>
              </div>
            </div>

            <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex items-center justify-between gap-4">
                <div>
                  <p className="text-sm font-semibold uppercase tracking-[0.24em] text-slate-500">Resultado</p>
                  <h3 className="mt-2 text-xl font-semibold text-slate-900">
                    {paymentValidated ? 'Sin observaciones detectadas' : 'Observación en archivos enviados'}
                  </h3>
                </div>
                <div className={`rounded-2xl px-4 py-2 text-sm font-semibold ${paymentValidated ? 'bg-emerald-100 text-emerald-700' : 'bg-amber-100 text-amber-800'}`}>
                  {paymentValidated ? 'Validado' : 'Requiere atención'}
                </div>
              </div>

              <div className="mt-6 space-y-4 text-sm text-slate-600">
                {paymentValidated ? (
                  <p>
                    Tu solicitud está en buen camino. De manera visual vemos que el pago y los archivos adjuntos no presentan observaciones inmediatas.
                  </p>
                ) : (
                  <p>
                    Puede existir alguna inconsistencia en los archivos o datos cargados. Revisa especialmente el DNI, la fotografía y los documentos adjuntos.
                  </p>
                )}

                <ul className="space-y-2">
                  <li className="flex items-start gap-2">
                    <span className="mt-1 h-2.5 w-2.5 rounded-full bg-slate-900" />
                    <span>Datos personales completos y legibles.</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <span className="mt-1 h-2.5 w-2.5 rounded-full bg-slate-900" />
                    <span>Documentos escaneados con buena resolución.</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <span className="mt-1 h-2.5 w-2.5 rounded-full bg-slate-900" />
                    <span>Comprobantes o recibos claros y visibles.</span>
                  </li>
                </ul>
              </div>
            </div>
          </div>

          <div className="space-y-6">
            <div className="rounded-3xl border border-slate-200 bg-slate-50 p-6">
              <p className="text-sm uppercase tracking-[0.24em] text-slate-500">Acción recomendada</p>
              <div className="mt-4 space-y-4 text-sm text-slate-700">
                <p>
                  {paymentValidated ? 'Todo se muestra correcto en este diseño. Si deseas, puedes regresar y continuar con tu inscripción.' : 'Si existe una observación, envía un código de verificación a tu correo y podrás editar toda tu información.'}
                </p>
                <div className="rounded-3xl bg-white p-4 shadow-sm">
                  <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Correo de contacto</p>
                  <p className="mt-2 text-sm font-semibold text-slate-900">{emailValue || 'correo@ejemplo.com'}</p>
                </div>
              </div>
            </div>

            {!paymentValidated && (
              <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
                <p className="text-sm font-semibold text-slate-900">Verificación por correo</p>
                <p className="mt-2 text-sm text-slate-600">
                  Recibirás un código para volver a ingresar y editar tu información si encuentras observaciones.
                </p>
                <button
                  type="button"
                  className="mt-5 inline-flex w-full items-center justify-center rounded-2xl bg-sky-600 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-sky-500/10 transition hover:bg-sky-700"
                >
                  Solicitar código de verificación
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
