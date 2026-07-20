// @ts-nocheck
import { useState, useEffect } from 'react'
import AdminNavigation from './AdminNavigation'
import StudentsTable from './StudentsTable'
import StudentDetailModal from './StudentDetailModal'
import type { StudentData } from './StudentsTable'
import type { FormData } from '../App'
import { fetchPostulantes, fetchPostulanteDetalle, type StudentListItem } from '../api'

interface AdminDashboardProps {
  onLogout: () => void
}

// Tipo combinado para el modal
type StudentWithDetails = Omit<FormData, 'pagoValidado'> & {
  id: number
  pagoValidado: string
  estadoRegistro: string
}

export default function AdminDashboard({ onLogout }: AdminDashboardProps) {
  const [selectedStudent, setSelectedStudent] = useState<StudentWithDetails | null>(null)
  const [showDetailModal, setShowDetailModal] = useState(false)
  const [students, setStudents] = useState<StudentData[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [loadError, setLoadError] = useState('')

  const loadStudents = async () => {
    setIsLoading(true)
    setLoadError('')
    try {
      const data = await fetchPostulantes()
      const mapped: StudentData[] = data.map((p: StudentListItem) => ({
        id: p.id,
        nombres: p.nombres,
        apellidos: `${p.apellido_paterno}${p.apellido_materno ? ' ' + p.apellido_materno : ''}`,
        dni: p.nro_documento,
        correo: p.correo || '',
        telefono: p.telefono1 || '',
        carrera: p.escuela_profesional || 'No definida',
        pagoValidado: p.pago_validado ? 'Sí' : 'No',
        estadoRegistro: p.estado_registro,
        tieneObservaciones: p.tiene_observaciones,
      }))
      setStudents(mapped)
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Error al cargar postulantes'
      setLoadError(msg)
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    loadStudents()
    const intervalId = setInterval(() => {
      // Background polling silencioso
      fetchPostulantes().then(data => {
        const mapped: StudentData[] = data.map((p: StudentListItem) => ({
          id: p.id,
          nombres: p.nombres,
          apellidos: `${p.apellido_paterno}${p.apellido_materno ? ' ' + p.apellido_materno : ''}`,
          dni: p.nro_documento,
          correo: p.correo || '',
          telefono: p.telefono1 || '',
          carrera: p.escuela_profesional || 'No definida',
          pagoValidado: p.pago_validado ? 'Sí' : 'No',
          estadoRegistro: p.estado_registro,
          tieneObservaciones: p.tiene_observaciones,
        }))
        setStudents(mapped)
      }).catch(console.error)
    }, 10000) // Polling cada 10s
    return () => clearInterval(intervalId)
  }, [])

  const handleEdit = async (student: StudentData) => {
    try {
      const p = await fetchPostulanteDetalle(student.id)
      
      const mapped: StudentWithDetails = {
        id: p.id,
        nombres: p.nombres,
        apellidoPaterno: p.apellido_paterno,
        apellidoMaterno: p.apellido_materno || '',
        tipoDocumento: p.tipo_documento,
        nroDocumento: p.nro_documento,
        fechaNacimiento: p.fecha_nacimiento || '',
        sexo: p.sexo || 'No especifica',
        procedencia: p.procedencia || 'Perú',
        paisNacimiento: p.pais_nacimiento || 'Perú',
        departamentoNacimiento: p.departamento_nacimiento || '',
        provinciaNacimiento: p.provincia_nacimiento || '',
        distritoNacimiento: p.distrito_nacimiento || '',
        departamentoDomicilio: p.departamento_domicilio || '',
        provinciaDomicilio: p.provincia_domicilio || '',
        distritoDomicilio: p.distrito_domicilio || '',
        direccion: p.direccion || '',
        correo: p.correo || '',
        telefono1: p.telefono1 || '',
        telefono2: p.telefono2 || '',
        trabaja: p.trabaja,
        ocupacion: p.ocupacion || '',
        condicionLaboral: p.condicion_laboral || '',
        institucionEmpresa: p.institucion_empresa || '',
        numeroHijos: p.numero_hijos || '0',
        tipoEducacion: p.tipo_educacion || 'Público',
        estudiosConcluidos: p.estudios_concluidos || 'Sí',
        departamentoEstudio: p.departamento_estudio || '',
        provinciaEstudio: p.provincia_estudio || '',
        institucionEducativa: p.institucion_educativa || '',
        periodoInicio: p.periodo_inicio || '',
        periodoFin: p.periodo_fin || '',
        discapacidad: p.discapacidad || 'Ninguna',
        discapacidadDetalle: p.discapacidad_detalle || '',
        preparacionUniversitaria: p.preparacion_universitaria || '',
        medioDifusion: p.medio_difusion || 'Internet',
        areaAcademica: p.area_academica || '',
        escuelaProfesional: p.escuela_profesional || 'No definida',
        programaAcademico: p.programa_academico || '',
        docIdentidad: '',
        certificadoEstudios: '',
        compromisoEstudios: '',
        declaracionAntecedentes: '',
        declaracionVeracidad: '',
        aceptaTerminos: p.acepta_terminos,
        proceso: p.proceso || '2026-1 – PROCESO DE ADMISIÓN 2026-1 ORDINARIO',
        modalidad: p.modalidad || 'ADMISIÓN ORDINARIA',
        estadoCivil: p.estado_civil || 'Soltero',
        educacionExtranjeroEsp: p.educacion_extranjero_esp || '',
        medioDifusionEspecifico: p.medio_difusion_especifico || '',
        pagoValidado: p.pago_validado ? 'Sí' : 'No',
        estadoRegistro: p.estado_registro,
        // Familiares
        familiarTipo: p.familiares?.[0]?.tipo_familiar || 'Ninguno',
        familiarNombre: p.familiares?.[0]?.nombre || '',
        familiarRelacion: p.familiares?.[0]?.relacion || '',
        familiarOcupacion: p.familiares?.[0]?.ocupacion || '',
        familiarCentro: p.familiares?.[0]?.centro_laboral || '',
        familiarTelefono: p.familiares?.[0]?.telefono || '',
        familiarCorreo: p.familiares?.[0]?.correo || '',
        // Extras directos para renderizar documentos reales
        documentosBackend: p.documentos || []
      } as any // Forzamos un poco el tipo por los documentos añadidos
      setSelectedStudent(mapped)
      setShowDetailModal(true)
    } catch (err: unknown) {
      alert('Error al obtener el detalle del postulante desde el backend.')
      console.error(err)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-100 to-slate-50 text-slate-900">
      <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
        <AdminNavigation onLogout={onLogout} />

        {/* Título y descripción */}
        <div className="mb-8">
          <h2 className="text-3xl font-bold text-slate-900">Alumnos Registrados</h2>
          <p className="mt-2 text-slate-600">
            Gestiona y visualiza todos los alumnos inscritos para el Proceso de Admisión 2026-1 de la Universidad Nacional San Luis Gonzaga de Ica.
          </p>
        </div>

        {/* Tabla de estudiantes */}
        <div className="rounded-3xl bg-white p-6 shadow-lg shadow-slate-300/30 ring-1 ring-slate-200">
          {isLoading ? (
            <div className="flex flex-col items-center justify-center py-16 text-slate-500">
              <svg className="animate-spin h-10 w-10 text-blue-500 mb-4" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/>
              </svg>
              <p className="text-sm font-medium">Cargando postulantes...</p>
            </div>
          ) : loadError ? (
            <div className="flex flex-col items-center justify-center py-16 text-red-500">
              <p className="text-base font-semibold mb-2">Error al cargar datos</p>
              <p className="text-sm text-slate-500">{loadError}</p>
              <p className="text-xs text-slate-400 mt-2">Verifica que el backend esté corriendo en http://localhost:8000</p>
            </div>
          ) : (
            <StudentsTable students={students} onEdit={handleEdit} />
          )}
        </div>
      </div>

      <StudentDetailModal
        visible={showDetailModal}
        student={selectedStudent}
        onClose={() => setShowDetailModal(false)}
      />
    </div>
  )
}
