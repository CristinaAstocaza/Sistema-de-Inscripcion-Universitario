import { useEffect, useState } from 'react'
import { X, Download, Eye, Send, Paperclip } from 'lucide-react'
import type { FormData } from '../App'
import { cambiarEstadoPostulante } from '../api'

interface StudentDetailModalProps {
  visible: boolean
  student: (Omit<FormData, 'pagoValidado'> & { id: number; pagoValidado: string; estadoRegistro: string; documentosBackend?: any[] }) | null
  onClose: () => void
}

export default function StudentDetailModal({ visible, student, onClose }: StudentDetailModalProps) {
  const [activeTab, setActiveTab] = useState<'personal' | 'documentos'>('personal')
  const [showObservationForm, setShowObservationForm] = useState(false)
  const [selectedObservationDocs, setSelectedObservationDocs] = useState<string[]>([])
  const [observationComment, setObservationComment] = useState('')
  const [observationMessage, setObservationMessage] = useState('')
  const [isSendingObs, setIsSendingObs] = useState(false)
  const [deletingDocId, setDeletingDocId] = useState<number | null>(null)
  const [localDocs, setLocalDocs] = useState<any[] | undefined>(undefined)
  const [previewDoc, setPreviewDoc] = useState<{ url: string; name: string } | null>(null)

  useEffect(() => {
    if (!visible) {
      setShowObservationForm(false)
      setSelectedObservationDocs([])
      setObservationComment('')
      setObservationMessage('')
    } else {
      // Sincronizar docs locales al abrir el modal
      setLocalDocs(undefined)
    }
  }, [visible])

  if (!visible || !student) return null

  const requiredDocTypes = [
    { type: 'DNI', label: 'Documento Nacional de Identidad (DNI)' },
    { type: 'declaracion_veracidad', label: 'Declaración Jurada de Veracidad' },
    { type: 'certificado_estudios', label: 'Certificado de Estudios o Constancia de Logros' },
    { type: 'declaracion_antecedentes', label: 'Declaración Jurada de No Antecedentes Penales' },
    { type: 'compromiso_estudios', label: 'Compromiso de Entrega de Certificado' }
  ]

  // Usar docs locales si ya se eliminó algo en esta sesión
  const docsSource = localDocs !== undefined ? localDocs : (student.documentosBackend || [])
  const documentos = requiredDocTypes.map(req => {
    const backendDoc = docsSource.find((d: any) => d.tipo_documento === req.type)
    return {
      id: backendDoc?.id,
      type: req.type,
      name: req.label,
      uploaded: !!backendDoc,
      file: backendDoc?.nombre_archivo || null,
      url: backendDoc?.ruta_archivo || null
    }
  })

  // Descarga un archivo como blob para garantizar nombre y extensión correctos
  const handleDownload = async (url: string | null, filename: string | null) => {
    if (!url) return
    // Determinar nombre con extensión .pdf garantizada
    const rawName = filename || 'documento'
    const safeName = rawName.toLowerCase().endsWith('.pdf') ? rawName : `${rawName}.pdf`

    try {
      // Fetch como blob: evita restricciones de nombre en Cloudinary
      const res = await fetch(url)
      if (!res.ok) throw new Error('No se pudo descargar el archivo')
      const blob = await res.blob()
      const blobUrl = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = blobUrl
      a.download = safeName
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      window.URL.revokeObjectURL(blobUrl)
    } catch {
      // Fallback: abrir en nueva pestaña si el fetch falla (CORS u otro)
      window.open(url, '_blank', 'noopener,noreferrer')
    }
  }

  const handleView = (url: string | null, name: string | null) => {
    if (!url) return
    setPreviewDoc({ url, name: name || 'Documento' })
  }

  const handleDeleteDoc = async (docId: number | undefined) => {
    if (!docId) return
    if (!window.confirm('¿Eliminar este documento? Esta acción no se puede deshacer.')) return
    setDeletingDocId(docId)
    try {
      const token = localStorage.getItem('unica_admin_token')
      const hostname = window.location.hostname
      const res = await fetch(`http://${hostname}:8000/documentos/${docId}`, {
        method: 'DELETE',
        headers: { 'Authorization': `Bearer ${token}` },
      })
      if (!res.ok && res.status !== 204) {
        const err = await res.json().catch(() => ({ detail: 'Error desconocido' }))
        throw new Error(err.detail)
      }
      // Actualizar estado local quitando el doc eliminado
      const current = localDocs !== undefined ? localDocs : (student.documentosBackend || [])
      setLocalDocs(current.filter((d: any) => d.id !== docId))
    } catch (err: any) {
      alert(`Error al eliminar: ${err.message}`)
    } finally {
      setDeletingDocId(null)
    }
  }

  const renderField = (label: string, value: string | boolean, isEditable: boolean = false) => {
    return (
      <div className="space-y-1">
        <label className="text-xs font-medium text-slate-500 uppercase tracking-wide">{label}</label>
        <div className={`px-3 py-2 rounded-lg border ${isEditable ? 'border-blue-300 bg-blue-50' : 'border-slate-200 bg-slate-50'}`}>
          <p className="text-sm text-slate-900">
            {typeof value === 'boolean' ? (value ? 'Sí' : 'No') : value || '-'}
          </p>
        </div>
      </div>
    )
  }

  const toggleObservationDoc = (docType: string) => {
    setSelectedObservationDocs((current) =>
      current.includes(docType)
        ? current.filter((item) => item !== docType)
        : [...current, docType]
    )
  }

  const handleObservationSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (selectedObservationDocs.length === 0 || !observationComment.trim()) {
      setObservationMessage('Selecciona al menos un documento y escribe una observación.')
      return
    }
    setIsSendingObs(true)
    try {
      const token = localStorage.getItem('unica_admin_token')
      const hostname = window.location.hostname
      const BASE_URL = `http://${hostname}:8000`
      const res = await fetch(`${BASE_URL}/admin/postulantes/${student!.id}/observar-documentos`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
        body: JSON.stringify({
          documentos: selectedObservationDocs,
          comentario: observationComment,
        })
      })
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: 'Error desconocido' }))
        throw new Error(err.detail || 'Error al enviar observación')
      }
      setObservationMessage('✅ Observación enviada correctamente. Se notificó al estudiante por correo.')
      setShowObservationForm(false)
      setSelectedObservationDocs([])
      setObservationComment('')
    } catch (err: any) {
      setObservationMessage(`❌ ${err.message}`)
    } finally {
      setIsSendingObs(false)
    }
  }

  return (
    <>
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm p-4">
      <div className="w-full max-w-5xl mx-auto rounded-3xl bg-white shadow-2xl flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="sticky top-0 flex items-center justify-between border-b border-slate-200 bg-gradient-to-r from-blue-50 to-blue-100 px-8 py-6">
          <div>
            <h2 className="text-2xl font-bold text-slate-900">Información del Alumno</h2>
            <p className="text-sm text-slate-600 mt-1">{student.nombres} {student.apellidoPaterno}</p>
          </div>
          <button
            onClick={onClose}
            className="rounded-full p-2 hover:bg-white/50 transition"
          >
            <X size={24} className="text-slate-600" />
          </button>
        </div>

        {/* Tabs */}
        <div className="flex border-b border-slate-200 px-8">
          <button
            onClick={() => setActiveTab('personal')}
            className={`px-6 py-4 font-medium text-sm transition ${
              activeTab === 'personal'
                ? 'border-b-2 border-blue-600 text-blue-600'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Información Personal
          </button>
          <button
            onClick={() => setActiveTab('documentos')}
            className={`px-6 py-4 font-medium text-sm transition ${
              activeTab === 'documentos'
                ? 'border-b-2 border-blue-600 text-blue-600'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Documentos Requisitos
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {activeTab === 'personal' && (
            <div className="space-y-6">
              {/* Resumen Rápido */}
              <div>
                <h3 className="text-lg font-semibold text-slate-900 mb-4">Resumen Rápido</h3>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div className="rounded-lg bg-blue-50 p-4 border border-blue-200">
                    <p className="text-xs text-blue-600 font-medium mb-1">👤 Postulante</p>
                    <p className="text-sm font-semibold text-blue-900">{student.nombres} {student.apellidoPaterno}</p>
                  </div>
                  <div className="rounded-lg bg-green-50 p-4 border border-green-200">
                    <p className="text-xs text-green-600 font-medium mb-1">💳 Pago Validado</p>
                    <p className="text-sm font-semibold text-green-900">{student.pagoValidado}</p>
                  </div>
                  <div className="rounded-lg bg-purple-50 p-4 border border-purple-200">
                    <p className="text-xs text-purple-600 font-medium mb-1">ℹ️ Proceso</p>
                    <p className="text-sm font-semibold text-purple-900">{student.proceso}</p>
                  </div>
                </div>
              </div>

              {/* Datos Personales */}
              <div>
                <h3 className="text-lg font-semibold text-slate-900 mb-4">Datos Personales</h3>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  {renderField('Nombres', student.nombres)}
                  {renderField('Apellido Paterno', student.apellidoPaterno)}
                  {renderField('Apellido Materno', student.apellidoMaterno)}
                  {renderField('Tipo de Documento', student.tipoDocumento)}
                  {renderField('Nro. Documento', student.nroDocumento)}
                  {renderField('Sexo', student.sexo)}
                  {renderField('Fecha de Nacimiento', student.fechaNacimiento)}
                  {renderField('Estado Civil', student.estadoCivil)}
                  {renderField('Número de Hijos', student.numeroHijos)}
                </div>
              </div>

              {/* Procedencia y Lugar de Nacimiento */}
              <div>
                <h3 className="text-lg font-semibold text-slate-900 mb-4">Procedencia y Lugar de Nacimiento</h3>
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                  {renderField('Procedencia', student.procedencia)}
                  {renderField('País de Nacimiento', student.paisNacimiento)}
                  {renderField('Departamento', student.departamentoNacimiento)}
                  {renderField('Provincia', student.provinciaNacimiento)}
                  {renderField('Distrito', student.distritoNacimiento)}
                </div>
              </div>

              {/* Dirección y Contacto */}
              <div>
                <h3 className="text-lg font-semibold text-slate-900 mb-4">Dirección y Contacto</h3>
                <div className="space-y-4">
                  <div>
                    <h4 className="font-medium text-slate-700 mb-2">Domicilio Actual</h4>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                      {renderField('Departamento', student.departamentoDomicilio)}
                      {renderField('Provincia', student.provinciaDomicilio)}
                      {renderField('Distrito', student.distritoDomicilio)}
                      {renderField('Dirección Exacta', student.direccion)}
                    </div>
                  </div>
                  <div>
                    <h4 className="font-medium text-slate-700 mb-2">Datos de Contacto</h4>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                      {renderField('Correo Electrónico', student.correo)}
                      {renderField('Teléfono 1', student.telefono1)}
                      {renderField('Teléfono 2', student.telefono2)}
                    </div>
                  </div>
                </div>
              </div>

              {/* Ocupación */}
              <div>
                <h3 className="text-lg font-semibold text-slate-900 mb-4">Ocupación</h3>
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                  {renderField('¿Se encuentra trabajando?', student.trabaja)}
                  {student.trabaja && (
                    <>
                      {renderField('Ocupación/Cargo', student.ocupacion)}
                      {renderField('Condición Laboral', student.condicionLaboral)}
                      {renderField('Institución/Empresa', student.institucionEmpresa)}
                    </>
                  )}
                </div>
              </div>

              {/* Familiares y Apoderado */}
              <div>
                <h3 className="text-lg font-semibold text-slate-900 mb-4">Familiares y/o Apoderado</h3>
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                  {renderField('Tipo de Familiar', student.familiarTipo)}
                  {student.familiarTipo !== 'Ninguno' && (
                    <>
                      {renderField('Nombre', student.familiarNombre)}
                      {renderField('Relación', student.familiarRelacion)}
                      {renderField('Ocupación', student.familiarOcupacion)}
                      {renderField('Centro de Trabajo', student.familiarCentro)}
                      {renderField('Teléfono', student.familiarTelefono)}
                      {renderField('Correo', student.familiarCorreo)}
                    </>
                  )}
                </div>
              </div>

              {/* Estudios Secundarios */}
              <div>
                <h3 className="text-lg font-semibold text-slate-900 mb-4">Estudios Secundarios</h3>
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                  {renderField('Tipo de Educación', student.tipoEducacion)}
                  {renderField('Estudios Concluidos', student.estudiosConcluidos)}
                  {renderField('Departamento', student.departamentoEstudio)}
                  {renderField('Provincia', student.provinciaEstudio)}
                  {renderField('Institución Educativa', student.institucionEducativa)}
                  {renderField('Año Inicio', student.periodoInicio)}
                  {renderField('Año Fin', student.periodoFin)}
                </div>
              </div>

              {/* Información Adicional */}
              <div>
                <h3 className="text-lg font-semibold text-slate-900 mb-4">Información Adicional</h3>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  {renderField('¿Presenta discapacidad?', student.discapacidad)}
                  {student.discapacidad !== 'Ninguna' && renderField('Detalle de Discapacidad', student.discapacidadDetalle)}
                  {renderField('Preparación Universitaria', student.preparacionUniversitaria)}
                </div>
              </div>

              {/* Datos de Postulación */}
              <div>
                <h3 className="text-lg font-semibold text-slate-900 mb-4">Datos de Postulación</h3>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  {renderField('Medio por el cual se enteró', student.medioDifusion)}
                  {renderField('Área Académica', student.areaAcademica)}
                  {renderField('Escuela Profesional', student.escuelaProfesional)}
                  {renderField('Programa Académico', student.programaAcademico)}
                </div>
              </div>
            </div>
          )}

          {activeTab === 'documentos' && (
            <div className="space-y-4">
              <div className="flex items-center justify-between gap-3 flex-wrap">
                <h3 className="text-lg font-semibold text-slate-900 mb-0">Documentos Requisitos Obligatorios</h3>
                {student.estadoRegistro !== 'Matriculado' && student.estadoRegistro !== 'Completo' && (
                  <button
                    type="button"
                    onClick={() => setShowObservationForm((current) => !current)}
                    className="inline-flex items-center gap-2 rounded-lg bg-amber-600 px-4 py-2 text-sm font-semibold text-white hover:bg-amber-700 transition"
                  >
                    <Paperclip size={16} />
                    Registrar observación
                  </button>
                )}
              </div>

              {showObservationForm && (
                <form onSubmit={handleObservationSubmit} className="rounded-2xl border border-amber-200 bg-amber-50 p-4 space-y-4">
                  <div className="space-y-2">
                    <label className="text-xs font-semibold uppercase tracking-wide text-slate-600">Selecciona los documentos a observar</label>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                      {documentos.map((doc) => (
                        <label
                          key={doc.name}
                          className={`flex items-center gap-2 rounded-lg border px-3 py-2 text-sm cursor-pointer transition ${
                            !doc.uploaded ? 'opacity-40 cursor-not-allowed bg-white border-slate-200' :
                            selectedObservationDocs.includes(doc.type)
                              ? 'bg-amber-100 border-amber-400 text-amber-900 font-medium'
                              : 'bg-white border-slate-200 text-slate-700 hover:border-amber-300'
                          }`}
                        >
                          <input
                            type="checkbox"
                            className="accent-amber-600"
                            disabled={!doc.uploaded}
                            checked={selectedObservationDocs.includes(doc.type)}
                            onChange={() => doc.uploaded && toggleObservationDoc(doc.type)}
                          />
                          <span>{doc.name}</span>
                        </label>
                      ))}
                    </div>
                  </div>

                  <div className="space-y-1">
                    <label className="text-xs font-semibold uppercase tracking-wide text-slate-600">Motivo de la observación</label>
                    <textarea
                      rows={3}
                      value={observationComment}
                      onChange={(e) => setObservationComment(e.target.value)}
                      placeholder="Ej: El DNI está borroso, por favor sube una copia más clara."
                      className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-amber-500"
                    />
                  </div>

                  <div className="flex items-center gap-3 flex-wrap">
                    <button
                      type="submit"
                      disabled={isSendingObs || selectedObservationDocs.length === 0 || !observationComment.trim()}
                      className="inline-flex items-center gap-2 rounded-lg bg-amber-600 px-4 py-2 text-sm font-semibold text-white hover:bg-amber-700 transition disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                      <Send size={16} />
                      {isSendingObs ? 'Enviando...' : 'Enviar observación'}
                    </button>
                    <button
                      type="button"
                      onClick={() => { setShowObservationForm(false); setObservationMessage('') }}
                      className="inline-flex items-center rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-white transition"
                    >
                      Cancelar
                    </button>
                    {observationMessage && (
                      <p className={`text-sm ${observationMessage.startsWith('❌') ? 'text-red-700' : 'text-green-700'}`}>{observationMessage}</p>
                    )}
                  </div>
                </form>
              )}

              <div className="space-y-3">
                {documentos.map((doc, idx) => (
                  <div
                    key={idx}
                    className={`flex items-center justify-between p-4 rounded-lg border ${
                      doc.uploaded
                        ? 'border-green-200 bg-green-50'
                        : 'border-slate-200 bg-slate-50'
                    }`}
                  >
                    <div className="flex-1">
                      <p className="font-medium text-slate-900">{doc.name}</p>
                      {doc.uploaded && <p className="text-xs text-slate-500 mt-0.5">{doc.file}</p>}
                    </div>
                    <div className="flex items-center gap-1 ml-4">
                      {doc.uploaded ? (
                        <>
                          <button 
                            onClick={() => handleView(doc.url, doc.name)}
                            title="Vista previa"
                            className="p-2 rounded-lg hover:bg-green-200 transition text-green-700" 
                            aria-label="Ver documento">
                            <Eye size={18} />
                          </button>
                          <button 
                            onClick={() => handleDownload(doc.url, doc.file)}
                            title="Descargar PDF"
                            className="p-2 rounded-lg hover:bg-green-200 transition text-green-700" 
                            aria-label="Descargar documento">
                            <Download size={18} />
                          </button>
                        </>
                      ) : (
                        <span className="px-3 py-1 rounded-full bg-slate-200 text-slate-500 text-xs font-medium">
                          No subido
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>

              {/* Resumen de Documentos */}
              <div className="mt-8 p-4 rounded-lg bg-blue-50 border border-blue-200">
                <p className="text-sm text-blue-900">
                  <span className="font-semibold">Resumen:</span> {documentos.filter(d => d.uploaded).length} de {documentos.length} documentos subidos
                </p>
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="border-t border-slate-200 bg-slate-50 px-8 py-4 flex justify-between items-center rounded-b-3xl">
          <div>
            {student.estadoRegistro === 'Pendiente' && (
              <button
                onClick={async () => {
                  try {
                    await cambiarEstadoPostulante(student.id, 'Matriculado')
                    alert('Matrícula aprobada correctamente')
                    onClose()
                  } catch (error) {
                    alert('Error al aprobar matrícula')
                    console.error(error)
                  }
                }}
                className="px-6 py-2 rounded-lg bg-green-600 text-white font-medium hover:bg-green-700 transition"
              >
                Aprobar Matrícula
              </button>
            )}
          </div>
          <button
            onClick={onClose}
            className="px-6 py-2 rounded-lg border border-slate-300 text-slate-700 font-medium hover:bg-white transition"
          >
            Cerrar
          </button>
        </div>
      </div>
    </div>

  {/* Modal de preview de documento */}
  {previewDoc && (() => {
    const url = previewDoc.url
    const isPdf = url.toLowerCase().includes('.pdf') || url.includes('/raw/')
    // PDF.js viewer de Mozilla: carga el PDF via JS sin restricciones de iframe
    const pdfJsUrl = `https://mozilla.github.io/pdf.js/web/viewer.html?file=${encodeURIComponent(url)}`
    return (
      <div className="fixed inset-0 z-[60] flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
        <div className="relative w-full max-w-5xl bg-white rounded-2xl shadow-2xl overflow-hidden flex flex-col" style={{ height: '90vh' }}>
          {/* Header */}
          <div className="flex items-center justify-between px-5 py-3 border-b border-slate-200 bg-slate-50 flex-shrink-0">
            <div className="flex items-center gap-2">
              <span className="font-semibold text-slate-800 text-sm">{previewDoc.name}</span>
              {isPdf && <span className="text-xs bg-red-100 text-red-700 px-2 py-0.5 rounded-full font-medium">PDF</span>}
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => window.open(url, '_blank', 'noopener,noreferrer')}
                className="flex items-center gap-1 px-3 py-1.5 text-sm bg-slate-700 text-white rounded-lg hover:bg-slate-900 transition"
              >
                <Download size={14} /> Abrir en pestaña
              </button>
              <button
                onClick={() => setPreviewDoc(null)}
                className="p-2 rounded-lg text-slate-500 hover:text-red-600 hover:bg-red-50 transition"
              >
                <X size={20} />
              </button>
            </div>
          </div>
          {/* Content */}
          <div className="flex-1 overflow-hidden bg-slate-200">
            {isPdf ? (
              <iframe
                src={pdfJsUrl}
                className="w-full h-full border-0"
                title="Vista previa PDF"
              />
            ) : (
              <div className="w-full h-full flex items-center justify-center overflow-auto p-4">
                <img
                  src={url}
                  className="max-w-full max-h-full object-contain rounded-lg shadow"
                  alt="Vista previa"
                  onError={() => window.open(url, '_blank')}
                />
              </div>
            )}
          </div>
        </div>
      </div>
    )
  })()}

  </>
  )
}
