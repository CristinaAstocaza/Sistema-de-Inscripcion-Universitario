import asyncio
import random
import uuid
import httpx
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.verificacion import SesionVerificacion, DiccionarioDistractor, EstadoVerificacion
from app.schemas.verificacion import (
    DatosNormalizadosDTO, SunatDTO, SuneduDTO, EssaludDTO, MtcDTO
)

class IdentidadService:
    def __init__(self):
        self.timeout = 3.0

    async def _mock_sunat(self, dni: str) -> SunatDTO:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Intento de petición a API pública (ejemplo apis.net.pe o portal oficial)
                res = await client.get(f"https://api.apis.net.pe/v2/reniec/dni?numero={dni}", headers={"Referer": "https://apis.net.pe/"})
                res.raise_for_status()
                # Si respondiera correctamente con RUC...
                # (Simularemos que falló para que salte al except si no es un JSON válido o no tiene RUC)
                data = res.json()
                if "ruc" not in data: raise ValueError("No RUC found")
        except Exception as e:
            # Fallback: Datos simulados si hay error, captcha o timeout
            has_ruc = int(dni[-1]) % 2 == 0
            if has_ruc:
                return SunatDTO(
                    tiene_ruc=True, estado="ACTIVO", condicion="HABIDO",
                    ubigeo_departamento="Ica", ubigeo_provincia="Ica", ubigeo_distrito="Parcona"
                )
        return SunatDTO(tiene_ruc=False, estado="SIN REGISTRO", condicion="SIN REGISTRO")

    async def _mock_sunedu(self, dni: str) -> SuneduDTO:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                res = await client.get(f"https://enlinea.sunedu.gob.pe/api/grados/{dni}")
                res.raise_for_status()
        except Exception:
            # Fallback
            has_estudios = int(dni[0]) % 2 != 0
            if has_estudios:
                return SuneduDTO(
                    tiene_estudios=True, universidad="Universidad Nacional San Luis Gonzaga (UNICA)",
                    carrera="Ingeniería de Sistemas", grado="Bachiller"
                )
        return SuneduDTO(tiene_estudios=False)

    async def _mock_essalud(self, dni: str) -> EssaludDTO:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                res = await client.get(f"http://ww4.essalud.gob.pe:7777/acredita/?dni={dni}")
                res.raise_for_status()
        except Exception:
            # Fallback
            has_essalud = int(dni[1]) % 2 == 0
            if has_essalud:
                return EssaludDTO(
                    esta_afiliado=True, centro_asistencial="Hospital Augusto Hernández Mendoza (Ica)"
                )
        return EssaludDTO(esta_afiliado=False)

    async def _mock_mtc(self, dni: str) -> MtcDTO:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                res = await client.get(f"https://slcp.mtc.gob.pe/api/licencia/{dni}")
                res.raise_for_status()
        except Exception:
            # Fallback
            has_licencia = int(dni[2]) % 2 != 0
            if has_licencia:
                return MtcDTO(tiene_licencia=True, categoria="A-I", estado_licencia="VIGENTE")
        return MtcDTO(tiene_licencia=False)

    async def obtener_datos_consolidados(self, dni: str) -> DatosNormalizadosDTO:
        # Consultas concurrentes en bloques independientes
        results = await asyncio.gather(
            self._safe_mock(self._mock_sunat(dni), SunatDTO(tiene_ruc=False, estado="SIN REGISTRO", condicion="SIN REGISTRO")),
            self._safe_mock(self._mock_sunedu(dni), SuneduDTO(tiene_estudios=False)),
            self._safe_mock(self._mock_essalud(dni), EssaludDTO(esta_afiliado=False)),
            self._safe_mock(self._mock_mtc(dni), MtcDTO(tiene_licencia=False)),
            return_exceptions=False
        )
        return DatosNormalizadosDTO(
            dni=dni,
            sunat=results[0],
            sunedu=results[1],
            essalud=results[2],
            mtc=results[3]
        )

    async def _safe_mock(self, coroutine, default_response):
        try:
            res = await coroutine
            return res if res else default_response
        except Exception:
            return default_response

    def _get_distractores_db(self, db: Session, categoria: str, exclude_val: str, limit: int = 3) -> List[str]:
        distractores = db.query(DiccionarioDistractor.valor_distractor)\
            .filter(DiccionarioDistractor.categoria == categoria)\
            .filter(DiccionarioDistractor.valor_distractor != exclude_val)\
            .order_by(func.random()).limit(limit).all()
        return [d[0] for d in distractores]

    def _get_distractores_hardcoded(self, opciones: List[str], exclude_val: str, limit: int = 3) -> List[str]:
        filtradas = [op for op in opciones if op != exclude_val]
        random.shuffle(filtradas)
        return filtradas[:limit]

    def generar_cuestionario(self, db: Session, dto: DatosNormalizadosDTO, preguntas_mostradas: List[str]) -> Tuple[List[Dict], List[Dict]]:
        # Generar pool de preguntas base
        pool = []
        
        # Q1: Essalud (Geográfica)
        val_essalud = dto.essalud.centro_asistencial if dto.essalud.esta_afiliado else "No me encuentro afiliado a EsSalud (Tengo SIS / Seguro Privado / Ninguno)"
        dist_essalud = self._get_distractores_db(db, "hospitales_essalud", val_essalud)
        pool.append({
            "id": "essalud_centro",
            "enunciado": "¿A qué centro asistencial de EsSalud se encuentra asignado?",
            "correcta": val_essalud,
            "distractores": dist_essalud,
            "is_geo": True
        })

        # Q2: Sunat Departamento (Geográfica)
        val_dep = dto.sunat.ubigeo_departamento if dto.sunat.tiene_ruc else "No registro número de RUC en SUNAT"
        dist_dep = self._get_distractores_db(db, "departamentos_peru", val_dep)
        pool.append({
            "id": "sunat_dep",
            "enunciado": "¿En qué departamento se ubica su domicilio fiscal registrado en SUNAT?",
            "correcta": val_dep,
            "distractores": dist_dep,
            "is_geo": True
        })

        # Q3: Sunedu
        val_sunedu = dto.sunedu.universidad if dto.sunedu.tiene_estudios else "Otra universidad / Ninguna de las anteriores"
        dist_sunedu = self._get_distractores_db(db, "universidades", val_sunedu)
        pool.append({
            "id": "sunedu_uni",
            "enunciado": "¿En qué universidad registra estudios superiores?",
            "correcta": val_sunedu,
            "distractores": dist_sunedu,
            "is_geo": False
        })

        # Q4: MTC
        val_mtc = dto.mtc.categoria if dto.mtc.tiene_licencia else "No poseo licencia de conducir registrada en el MTC"
        dist_mtc = self._get_distractores_hardcoded(["A-I", "A-IIa", "A-IIb", "B-IIC", "A-IIIC", "A-IIIB"], val_mtc, limit=2)
        if dto.mtc.tiene_licencia:
            dist_mtc.append("No poseo licencia de conducir registrada en el MTC")
        else:
            dist_mtc.append(random.choice(["A-I", "A-IIa", "A-IIb", "B-IIC"]))
        
        pool.append({
            "id": "mtc_licencia",
            "enunciado": "¿Qué categoría de licencia de conducir posee actualmente?",
            "correcta": val_mtc,
            "distractores": dist_mtc,
            "is_geo": False
        })

        # Q5: Sunat Condicion
        val_cond = dto.sunat.condicion if dto.sunat.tiene_ruc else "No registro número de RUC en SUNAT"
        dist_cond = self._get_distractores_hardcoded(["HABIDO", "NO HABIDO", "NO HALLADO", "PENDIENTE", "SUSPENDIDO"], val_cond, limit=2)
        if dto.sunat.tiene_ruc:
            dist_cond.append("No registro número de RUC en SUNAT")
        else:
            dist_cond.append(random.choice(["HABIDO", "NO HABIDO", "NO HALLADO"]))
            
        pool.append({
            "id": "sunat_cond",
            "enunciado": "¿Cuál es su condición de contribuyente en SUNAT?",
            "correcta": val_cond,
            "distractores": dist_cond,
            "is_geo": False
        })

        # Q6: Sunat Estado
        val_est = dto.sunat.estado if dto.sunat.tiene_ruc else "No registro número de RUC en SUNAT"
        dist_est = self._get_distractores_hardcoded(["ACTIVO", "SUSPENSIÓN TEMPORAL", "BAJA DEFINITIVA", "SUSPENSIÓN DEFINITIVA", "RETENIDO"], val_est, limit=2)
        if dto.sunat.tiene_ruc:
            dist_est.append("No registro número de RUC en SUNAT")
        else:
            dist_est.append(random.choice(["ACTIVO", "BAJA DEFINITIVA", "SUSPENSIÓN TEMPORAL"]))
            
        pool.append({
            "id": "sunat_estado",
            "enunciado": "¿Cuál es el estado actual de su número de RUC?",
            "correcta": val_est,
            "distractores": dist_est,
            "is_geo": False
        })

        # Q7: MTC Estado
        val_mtc_est = dto.mtc.estado_licencia if dto.mtc.tiene_licencia else "No poseo licencia de conducir registrada en el MTC"
        dist_mtc_est = self._get_distractores_hardcoded(["VIGENTE", "VENCIDO", "RETENIDO", "SUSPENDIDO", "CANCELADO"], val_mtc_est, limit=2)
        if dto.mtc.tiene_licencia:
            dist_mtc_est.append("No poseo licencia de conducir registrada en el MTC")
        else:
            dist_mtc_est.append(random.choice(["VIGENTE", "VENCIDO", "RETENIDO"]))
            
        pool.append({
            "id": "mtc_estado",
            "enunciado": "¿Cuál es el estado actual de su licencia de conducir?",
            "correcta": val_mtc_est,
            "distractores": dist_mtc_est,
            "is_geo": False
        })

        # Filtrar exclusiones cuidando el pool geográfico
        pool_filtrado = []
        for q in pool:
            if q["id"] not in preguntas_mostradas:
                pool_filtrado.append(q)

        # Garantizar mix de al menos 2 geográficas
        geo_disponibles = [q for q in pool_filtrado if q["is_geo"]]
        non_geo_disponibles = [q for q in pool_filtrado if not q["is_geo"]]

        # Si por exclusión nos quedamos sin geográficas, ignoramos la exclusión para geográficas
        if len(geo_disponibles) < 2:
            geo_disponibles = [q for q in pool if q["is_geo"]]
        
        seleccion = []
        
        # Seleccionar 2 geográficas aleatorias
        random.shuffle(geo_disponibles)
        seleccion.extend(geo_disponibles[:2])
        
        # Seleccionar las 3 restantes del non_geo
        # Si faltan non_geo, completamos ignorando exclusión
        if len(non_geo_disponibles) < 3:
            non_geo_disponibles = [q for q in pool if not q["is_geo"] and q not in seleccion]
            
        random.shuffle(non_geo_disponibles)
        seleccion.extend(non_geo_disponibles[:3])

        # Mezclar todo (Fisher-Yates final de las 5 preguntas)
        random.shuffle(seleccion)
        seleccion = seleccion[:5]

        # Estructurar cuestionario (backend / frontend)
        cuestionario_backend = []
        cuestionario_frontend = []

        for q in seleccion:
            opciones = [{"id": str(uuid.uuid4()), "texto": dist, "correcta": False} for dist in q["distractores"]]
            opciones.append({"id": str(uuid.uuid4()), "texto": q["correcta"], "correcta": True})
            
            # Mezcla Fisher-Yates de opciones
            random.shuffle(opciones)

            cuestionario_backend.append({
                "id_pregunta": q["id"],
                "enunciado": q["enunciado"],
                "opciones": opciones
            })
            
            cuestionario_frontend.append({
                "id_pregunta": q["id"],
                "enunciado": q["enunciado"],
                "opciones": [{"id_opcion": opt["id"], "texto": opt["texto"]} for opt in opciones]
            })

        return cuestionario_backend, cuestionario_frontend

    def evaluar_cuestionario(self, respuestas_usuario: List[Dict], cuestionario_backend: List[Dict]) -> bool:
        correctas = 0
        for resp_usuario in respuestas_usuario:
            # Buscar la pregunta en el backend
            q_back = next((q for q in cuestionario_backend if q["id_pregunta"] == resp_usuario["id_pregunta"]), None)
            if q_back:
                # Verificar si la opción enviada es la correcta
                opt_correcta = next((o for o in q_back["opciones"] if o["correcta"]), None)
                if opt_correcta and opt_correcta["id"] == resp_usuario["id_opcion"]:
                    correctas += 1
        return correctas == len(cuestionario_backend) and len(cuestionario_backend) == 5
