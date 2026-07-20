import { useState, useEffect } from 'react'
import { HelpCircle, X } from 'lucide-react'
import { toast } from 'react-hot-toast'
import voucherImg from '../assets/voucher.png'

interface PaymentItem {
  tipo: string
  operacion: string
  monto: string
  fecha: string
}

interface PaymentModalProps {
  visible: boolean
  onClose: () => void
  payments: PaymentItem[]
  requiredTotal: number
  onSave: (confirmedPayments: PaymentItem[]) => void
}

export default function PaymentModal({
  visible,
  onClose,
  payments,
  requiredTotal,
  onSave,
}: PaymentModalProps) {
  const [showGuide, setShowGuide] = useState(false)
  
  const [localPayments, setLocalPayments] = useState<PaymentItem[]>([])
  const [localNewPayment, setLocalNewPayment] = useState<PaymentItem>({
    tipo: 'Entidad Financiera (Banco/Caja)',
    operacion: '',
    monto: '',
    fecha: ''
  })

  // Sincronizar solo cuando el modal se abre para evitar mutaciones fantasmas en el fondo
  useEffect(() => {
    if (visible) {
      setLocalPayments([...payments])
      setLocalNewPayment({
        tipo: 'Entidad Financiera (Banco/Caja)',
        operacion: '',
        monto: '',
        fecha: ''
      })
    }
  }, [visible, payments])

  if (!visible) return null

  const pagoOptions = ['Entidad Financiera (Banco/Caja)', 'Depósito en efectivo', 'Transferencia']

  const localPaymentTotal = localPayments.reduce((sum, item) => sum + parseFloat(item.monto || '0'), 0)

  const handleLocalAdd = () => {
    if (!localNewPayment.tipo || !localNewPayment.operacion || !localNewPayment.monto || !localNewPayment.fecha) {
      toast.error('Complete todos los campos del comprobante', { position: 'top-center' })
      return
    }

    if (localPayments.some(p => p.operacion === localNewPayment.operacion)) {
      toast.error('El número de operación ya ha sido ingresado', { position: 'top-center' })
      return
    }

    // Usar la fecha actual en la zona local, ajustando para evitar problemas de UTC
    const today = new Date();
    // Obtener YYYY-MM-DD local
    const yyyy = today.getFullYear();
    const mm = String(today.getMonth() + 1).padStart(2, '0');
    const dd = String(today.getDate()).padStart(2, '0');
    const localTodayStr = `${yyyy}-${mm}-${dd}`;

    if (localNewPayment.fecha > localTodayStr) {
      toast.error('La fecha del comprobante no puede ser mayor a hoy', { position: 'top-center' })
      return
    }
    
    const newMonto = parseFloat(localNewPayment.monto)
    if (isNaN(newMonto) || newMonto <= 0) {
      toast.error('Ingrese un monto válido', { position: 'top-center' })
      return
    }

    const nextTotal = localPaymentTotal + newMonto

    if (nextTotal > requiredTotal) {
      toast.error(
        `El monto total ingresado (S/. ${nextTotal.toFixed(2)}) supera el límite permitido de S/. ${requiredTotal.toFixed(2)}. Su expediente quedará bloqueado para auditoría manual.`,
        { duration: 5000, position: 'top-center' }
      )
      return
    }

    setLocalPayments([...localPayments, localNewPayment])
    setLocalNewPayment({ ...localNewPayment, operacion: '', monto: '', fecha: '' })
  }

  const handleLocalRemove = (indexToRemove: number) => {
    setLocalPayments(localPayments.filter((_, idx) => idx !== indexToRemove))
  }

  const handleLocalSave = () => {
    if (localPaymentTotal < requiredTotal) {
      toast.error(`Falta completar el pago correspondiente. El monto total requerido es S/. ${requiredTotal.toFixed(2)}`, { 
        position: 'top-center',
        duration: 4000
      })
      return
    }
    onSave(localPayments)
    onClose()
  }

  // Obtener fecha actual en formato YYYY-MM-DD para el atributo max del input
  const today = new Date();
  const yyyy = today.getFullYear();
  const mm = String(today.getMonth() + 1).padStart(2, '0');
  const dd = String(today.getDate()).padStart(2, '0');
  const localTodayStr = `${yyyy}-${mm}-${dd}`;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 px-4 py-6">
      <div className="max-w-3xl rounded-3xl bg-white p-6 shadow-2xl shadow-slate-900/30">
        <div className="mb-6 flex items-center justify-between gap-3">
          <div>
            <p className="text-sm uppercase tracking-[0.25em] text-slate-500">Datos del pago</p>
            <h3 className="text-xl font-semibold text-slate-900">Monto requerido: S/. {requiredTotal.toFixed(2)}</h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="inline-flex h-11 w-11 items-center justify-center rounded-full border border-slate-200 text-slate-600 transition hover:bg-slate-100"
          >
            ✕
          </button>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <label className="space-y-2 text-sm font-medium text-slate-700">
            Pago por
            <select
              value={localNewPayment.tipo}
              onChange={(event) => setLocalNewPayment({ ...localNewPayment, tipo: event.target.value })}
              className="w-full rounded-2xl border border-slate-300 bg-slate-50 px-4 py-3 text-sm text-slate-900 outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-200"
            >
              {pagoOptions.map((option) => (
                <option key={option}>{option}</option>
              ))}
            </select>
          </label>
          <label className="space-y-2 text-sm font-medium text-slate-700">
            <div className="flex items-center gap-2">
              Nro. Operación
              <button 
                type="button" 
                onClick={() => setShowGuide(true)}
                className="text-slate-400 hover:text-sky-600 transition-colors"
                title="Ver guía de voucher"
              >
                <HelpCircle size={16} />
              </button>
            </div>
            <input
              value={localNewPayment.operacion}
              onChange={(event) => setLocalNewPayment({ ...localNewPayment, operacion: event.target.value })}
              placeholder="Nro. Operación"
              className="w-full rounded-2xl border border-slate-300 bg-slate-50 px-4 py-3 text-sm text-slate-900 outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-200"
            />
          </label>
          <label className="space-y-2 text-sm font-medium text-slate-700">
            Monto
            <input
              value={localNewPayment.monto}
              onChange={(event) => setLocalNewPayment({ ...localNewPayment, monto: event.target.value })}
              placeholder="Monto"
              type="number"
              min={0}
              className="w-full rounded-2xl border border-slate-300 bg-slate-50 px-4 py-3 text-sm text-slate-900 outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-200"
            />
          </label>
          <label className="space-y-2 text-sm font-medium text-slate-700">
            Fecha
            <input
              type="date"
              max={localTodayStr}
              value={localNewPayment.fecha}
              onChange={(event) => setLocalNewPayment({ ...localNewPayment, fecha: event.target.value })}
              className="w-full rounded-2xl border border-slate-300 bg-slate-50 px-4 py-3 text-sm text-slate-900 outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-200"
            />
          </label>
        </div>

        <div className="mt-4 flex flex-wrap items-center justify-between gap-4">
          <button
            type="button"
            onClick={handleLocalAdd}
            className="inline-flex items-center gap-2 rounded-2xl bg-orange-500 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-orange-400/20 transition hover:bg-orange-600"
          >
            Agregar
          </button>
          <div className="text-sm text-slate-500">Mostrar {localPayments.length} registro(s)</div>
        </div>

        <div className="mt-6 overflow-hidden rounded-3xl border border-slate-200 bg-slate-50">
          <div className="grid grid-cols-[1.4fr_1fr_1fr_1.2fr_0.8fr] gap-2 bg-slate-100 px-4 py-3 text-xs uppercase tracking-[0.2em] text-slate-500">
            <span>Tipo</span>
            <span>Nro. Operación</span>
            <span>Monto</span>
            <span>Fecha</span>
            <span>Opciones</span>
          </div>
          {localPayments.length === 0 ? (
            <div className="px-4 py-8 text-center text-sm text-slate-500">Ningún dato disponible en esta tabla</div>
          ) : (
            localPayments.map((item, index) => (
              <div key={`${item.operacion}-${index}`} className="grid grid-cols-[1.4fr_1fr_1fr_1.2fr_0.8fr] gap-2 border-t border-slate-200 px-4 py-4 text-sm text-slate-700">
                <span>{item.tipo}</span>
                <span>{item.operacion}</span>
                <span>S/. {item.monto}</span>
                <span>{item.fecha}</span>
                <button
                  type="button"
                  onClick={() => handleLocalRemove(index)}
                  className="rounded-2xl bg-slate-100 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-200"
                >
                  Eliminar
                </button>
              </div>
            ))
          )}
        </div>

        <div className="mt-5 flex items-center justify-between rounded-3xl bg-slate-100 px-5 py-4 text-sm text-slate-700">
          <span>Total ingresado</span>
          <span className="font-semibold">S/. {localPaymentTotal.toFixed(2)}</span>
        </div>

        <div className="mt-6 flex justify-end gap-3">
          <button
            type="button"
            onClick={onClose}
            className="rounded-2xl bg-slate-100 px-5 py-3 text-sm font-semibold text-slate-700 transition hover:bg-slate-200"
          >
            Cerrar
          </button>
          <button
            type="button"
            onClick={handleLocalSave}
            className="rounded-2xl bg-emerald-600 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-emerald-500/20 transition hover:bg-emerald-700"
          >
            Guardar
          </button>
        </div>
      </div>

      {/* Modal de Guía de Voucher */}
      {showGuide && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center bg-slate-950/80 px-4 py-6 backdrop-blur-sm">
          <div className="relative max-w-4xl overflow-hidden rounded-3xl bg-white shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-100 px-6 py-4">
              <h3 className="text-lg font-semibold text-slate-900">Guía de Voucher</h3>
              <button 
                onClick={() => setShowGuide(false)}
                className="rounded-full p-2 text-slate-500 transition-colors hover:bg-slate-100 hover:text-slate-900"
              >
                <X size={20} />
              </button>
            </div>
            <div className="bg-slate-50 p-6">
              <img 
                src={voucherImg} 
                alt="Guía de comprobante de pago" 
                className="max-h-[70vh] w-auto rounded-xl object-contain shadow-sm"
              />
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
