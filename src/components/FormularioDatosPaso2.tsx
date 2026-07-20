import React, { useState } from 'react';
import { User, Mail, Phone, GraduationCap, Camera, ArrowRight, RefreshCw } from 'lucide-react';
import toast from 'react-hot-toast';

interface FormularioProps {
  dni: string;
  onSuccess: () => void;
}

export default function FormularioDatosPaso2({ dni, onSuccess }: FormularioProps) {
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    nombres: '',
    apellidos: '',
    correo: '',
    telefono: '',
    carrera: ''
  });
  const [previewFoto, setPreviewFoto] = useState<string | null>(null);
  const [fileFotoBase64, setFileFotoBase64] = useState<string | null>(null);

  const registrarDatos = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!fileFotoBase64) {
      toast.error("Por favor, seleccione una fotografía oficial para su fotocheck.");
      return;
    }

    setLoading(true);
    const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';

    try {
      // 1. Subir fileFotoBase64 al endpoint del backend para guardarlo en Cloudinary como 'foto_oficial'
      const uploadRes = await fetch(`${apiUrl}/api/matricula/subir-foto-oficial`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          dni,
          foto_base64: fileFotoBase64
        })
      });

      if (!uploadRes.ok) {
        throw new Error("No se pudo subir la fotografía. Intente nuevamente.");
      }

      const uploadData = await uploadRes.json();
      const fotoUrl = uploadData.url;

      // 2. Enviar formData + la URL de la foto resultante a /api/matricula/guardar-datos
      const saveRes = await fetch(`${apiUrl}/api/matricula/guardar-datos`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          dni,
          ...formData,
          foto_fotocheck_url: fotoUrl
        })
      });

      if (!saveRes.ok) {
        throw new Error("No se pudieron guardar los datos personales.");
      }

      toast.success("Datos y foto registrados correctamente.");
      onSuccess(); // Dispara la transición al Paso 3 (Fotocheck)
    } catch (error: any) {
      toast.error(error.message);
    } finally {
      setLoading(false);
    }
  };

  const manejarCambioFoto = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      if (file.size > 5 * 1024 * 1024) {
        toast.error("La imagen debe pesar menos de 5MB.");
        return;
      }
      const reader = new FileReader();
      reader.onloadend = () => {
        const base64String = reader.result as string;
        setPreviewFoto(base64String);
        setFileFotoBase64(base64String);
      };
      reader.readAsDataURL(file);
    }
  };

  const manejarArrastre = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
  };

  const soltarImagen = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    const file = e.dataTransfer.files?.[0];
    if (file && file.type.startsWith('image/')) {
      if (file.size > 5 * 1024 * 1024) {
        toast.error("La imagen debe pesar menos de 5MB.");
        return;
      }
      const reader = new FileReader();
      reader.onloadend = () => {
        const base64String = reader.result as string;
        setPreviewFoto(base64String);
        setFileFotoBase64(base64String);
      };
      reader.readAsDataURL(file);
    } else {
      toast.error("Por favor, suelte un archivo de imagen válido (.jpg, .png)");
    }
  };

  return (
    <form onSubmit={registrarDatos} className="max-w-2xl mx-auto p-6 bg-white rounded-xl shadow-lg border border-gray-100 font-sans">
      <div className="flex items-center gap-3 border-b border-gray-100 pb-4 mb-6">
        <User className="h-8 w-8 text-indigo-600" />
        <div>
          <h2 className="text-xl font-bold text-gray-800">Paso 2: Datos Personales del Estudiante</h2>
          <p className="text-sm text-gray-500">DNI Verificado: <span className="font-mono bg-gray-100 px-2 py-0.5 rounded text-indigo-700 font-bold">{dni}</span></p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Nombres */}
        <div className="space-y-1">
          <label className="text-sm font-medium text-gray-700">Nombres Completos</label>
          <input required type="text" value={formData.nombres} onChange={e => setFormData({...formData, nombres: e.target.value})} className="w-full px-3 py-2 border border-gray-300 rounded-lg outline-none focus:ring-2 focus:ring-indigo-500" />
        </div>

        {/* Apellidos */}
        <div className="space-y-1">
          <label className="text-sm font-medium text-gray-700">Apellidos Completos</label>
          <input required type="text" value={formData.apellidos} onChange={e => setFormData({...formData, apellidos: e.target.value})} className="w-full px-3 py-2 border border-gray-300 rounded-lg outline-none focus:ring-2 focus:ring-indigo-500" />
        </div>

        {/* Correo */}
        <div className="space-y-1">
          <label className="text-sm font-medium text-gray-700 flex items-center gap-1.5"><Mail className="h-4 w-4 text-gray-400"/> Correo Electrónico</label>
          <input required type="email" value={formData.correo} onChange={e => setFormData({...formData, correo: e.target.value})} className="w-full px-3 py-2 border border-gray-300 rounded-lg outline-none focus:ring-2 focus:ring-indigo-500" />
        </div>

        {/* Teléfono */}
        <div className="space-y-1">
          <label className="text-sm font-medium text-gray-700 flex items-center gap-1.5"><Phone className="h-4 w-4 text-gray-400"/> Número Celular</label>
          <input required type="text" maxLength={9} minLength={9} value={formData.telefono} onChange={e => setFormData({...formData, telefono: e.target.value.replace(/\D/g, '')})} className="w-full px-3 py-2 border border-gray-300 rounded-lg outline-none focus:ring-2 focus:ring-indigo-500" />
        </div>

        {/* Carrera */}
        <div className="space-y-1 md:col-span-2">
          <label className="text-sm font-medium text-gray-700 flex items-center gap-1.5"><GraduationCap className="h-4 w-4 text-gray-400"/> Programa de Estudios / Carrera</label>
          <select required value={formData.carrera} onChange={e => setFormData({...formData, carrera: e.target.value})} className="w-full px-3 py-2 border border-gray-300 rounded-lg outline-none focus:ring-2 focus:ring-indigo-500 bg-white">
            <option value="">Seleccione una carrera (Sede Ica)</option>
            <option value="Ingeniería de Sistemas e Informática">Ingeniería de Sistemas e Informática</option>
            <option value="Administración y Negocios Internacionales">Administración y Negocios Internacionales</option>
            <option value="Derecho">Derecho</option>
            <option value="Psicología">Psicología</option>
            <option value="Ingeniería Civil">Ingeniería Civil</option>
          </select>
        </div>

        {/* Carga de Foto de Fotocheck */}
        <div 
          className="md:col-span-2 border-2 border-dashed border-gray-300 hover:border-indigo-400 transition-colors rounded-xl p-4 flex flex-col items-center justify-center bg-gray-50/50"
          onDragOver={manejarArrastre}
          onDragEnter={manejarArrastre}
          onDrop={soltarImagen}
        >
          <span className="text-sm font-semibold text-gray-800 mb-2">Fotografía Oficial para Fotocheck</span>
          <div className="flex items-center gap-6 w-full max-w-md">
            <div className="w-24 h-32 bg-gray-200 rounded-lg overflow-hidden border border-gray-300 flex items-center justify-center flex-shrink-0 relative shadow-inner">
              {previewFoto ? (
                <img src={previewFoto} alt="Preview" className="w-full h-full object-cover" />
              ) : (
                <Camera className="h-8 w-8 text-gray-400" />
              )}
            </div>
            <div className="flex-1 space-y-2">
              <p className="text-xs text-gray-500 leading-normal">
                Suba una foto tipo pasaporte sobre fondo blanco, enfocando el rostro nítidamente. Opcionalmente puede arrastrar y soltar la imagen aquí.
              </p>
              <input required={!fileFotoBase64} type="file" accept="image/png, image/jpeg, image/jpg" onChange={manejarCambioFoto} className="text-xs file:mr-4 file:py-1.5 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100 cursor-pointer w-full text-gray-500" />
            </div>
          </div>
        </div>
      </div>

      <button
        type="submit" disabled={loading}
        className="w-full py-3 bg-indigo-600 hover:bg-indigo-700 text-white font-semibold rounded-lg transition shadow-md mt-6 flex items-center justify-center gap-2 disabled:bg-gray-400"
      >
        {loading ? <RefreshCw className="h-5 w-5 animate-spin" /> : <>Guardar y Generar Fotocheck <ArrowRight className="h-5 w-5"/></>}
      </button>
    </form>
  );
}
