import sys
import os
import json
import logging
from fastapi.testclient import TestClient

# Añadir el directorio actual al PYTHONPATH para que encuentre 'app'
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app.main import app
from app.database import SessionLocal, engine
from app.models.verificacion import Base, SesionVerificacion

# Configurar logs básicos
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

client = TestClient(app)

def limpiar_sesiones(dni: str):
    db = SessionLocal()
    db.query(SesionVerificacion).filter(SesionVerificacion.dni == dni).delete()
    db.commit()
    db.close()

def obtener_correctas(id_sesion: str):
    # Función auxiliar para sacar las correctas directamente de la BD (como somos backend, podemos)
    db = SessionLocal()
    sesion = db.query(SesionVerificacion).filter_by(id_sesion=id_sesion).first()
    correctas = {}
    if sesion:
        for q in sesion.cuestionario_generado:
            for opt in q["opciones"]:
                if opt["correcta"]:
                    correctas[q["id_pregunta"]] = opt["id"]
    db.close()
    return correctas

def escenario_a():
    logging.info("="*50)
    logging.info("ESCENARIO A: El Alumno Distraído (Ruta Feliz con Reintentos)")
    logging.info("="*50)
    
    dni = "12345678"
    limpiar_sesiones(dni)
    
    # Intento 1: Iniciar
    logging.info("--- POST /api/verificacion/iniciar (Intento 1)")
    response = client.post("/api/verificacion/iniciar", json={"dni": dni})
    data1 = response.json()
    print("Respuesta Iniciar 1:")
    print(json.dumps(data1, indent=2, ensure_ascii=False))
    
    id_sesion1 = data1["id_sesion"]
    preguntas1 = data1["preguntas"]
    
    # Extraer las correctas desde la BD para saber cuáles son
    correctas_bd = obtener_correctas(id_sesion1)
    
    # Armar payload fallando 1 pregunta
    respuestas_intento_1 = []
    for i, q in enumerate(preguntas1):
        if i == 0:
            # Fallar a propósito
            id_mala = next(opt["id_opcion"] for opt in q["opciones"] if opt["id_opcion"] != correctas_bd[q["id_pregunta"]])
            respuestas_intento_1.append({"id_pregunta": q["id_pregunta"], "id_opcion": id_mala})
        else:
            respuestas_intento_1.append({"id_pregunta": q["id_pregunta"], "id_opcion": correctas_bd[q["id_pregunta"]]})
            
    logging.info("--- POST /api/verificacion/evaluar (Fallando 1 pregunta)")
    response_eval1 = client.post(f"/api/verificacion/evaluar/{id_sesion1}", json={"respuestas": respuestas_intento_1})
    print("Respuesta Evaluar 1:")
    print(json.dumps(response_eval1.json(), indent=2, ensure_ascii=False))
    
    # Intento 2: Iniciar nuevamente
    logging.info("--- POST /api/verificacion/iniciar (Intento 2)")
    response2 = client.post("/api/verificacion/iniciar", json={"dni": dni})
    data2 = response2.json()
    print("Respuesta Iniciar 2:")
    print(json.dumps(data2, indent=2, ensure_ascii=False))
    
    id_sesion2 = data2["id_sesion"]
    preguntas2 = data2["preguntas"]
    
    # Verificar que son distintas
    ids_p1 = set([q["id_pregunta"] for q in preguntas1])
    ids_p2 = set([q["id_pregunta"] for q in preguntas2])
    interseccion = ids_p1.intersection(ids_p2)
    logging.info(f"Preguntas repetidas entre Intento 1 y 2: {len(interseccion)}")
    
    # Responder todas correctamente
    correctas_bd2 = obtener_correctas(id_sesion2)
    respuestas_intento_2 = []
    for q in preguntas2:
        respuestas_intento_2.append({"id_pregunta": q["id_pregunta"], "id_opcion": correctas_bd2[q["id_pregunta"]]})
        
    logging.info("--- POST /api/verificacion/evaluar (Aprobando 5/5)")
    response_eval2 = client.post(f"/api/verificacion/evaluar/{id_sesion2}", json={"respuestas": respuestas_intento_2})
    print("Respuesta Evaluar 2:")
    print(json.dumps(response_eval2.json(), indent=2, ensure_ascii=False))

def escenario_b():
    logging.info("\n" + "="*50)
    logging.info("ESCENARIO B: El Ataque del Suplantador (Shadow Blocking Activo)")
    logging.info("="*50)
    
    dni_atacante = "99999999"
    limpiar_sesiones(dni_atacante)
    
    # Fallar 6 veces
    for i in range(1, 7):
        logging.info(f"--- Intento {i} de ataque")
        res_init = client.post("/api/verificacion/iniciar", json={"dni": dni_atacante})
        data_init = res_init.json()
        id_sesion = data_init["id_sesion"]
        
        # Enviar vacío o cualquier cosa (falla)
        res_eval = client.post(f"/api/verificacion/evaluar/{id_sesion}", json={"respuestas": []})
        data_eval = res_eval.json()
        
        if i >= 5:
            logging.info(f"Mensaje tras fallar Intento {i}: {data_eval.get('mensaje_especial')}")
            
    # Intento 7: Iniciar
    logging.info("--- POST /api/verificacion/iniciar (Intento 7 - Mágico)")
    res_init7 = client.post("/api/verificacion/iniciar", json={"dni": dni_atacante})
    data_init7 = res_init7.json()
    id_sesion7 = data_init7["id_sesion"]
    logging.info(f"Mensaje devuelto en Iniciar (Intento 7): {data_init7.get('mensaje')}")
    
    # Responder mágicamente bien
    correctas_bd7 = obtener_correctas(id_sesion7)
    respuestas_intento_7 = []
    for q in data_init7["preguntas"]:
        respuestas_intento_7.append({"id_pregunta": q["id_pregunta"], "id_opcion": correctas_bd7[q["id_pregunta"]]})
        
    logging.info("--- POST /api/verificacion/evaluar (Acertando 5/5 en Intento 7)")
    res_eval7 = client.post(f"/api/verificacion/evaluar/{id_sesion7}", json={"respuestas": respuestas_intento_7})
    print("Respuesta final del Suplantador:")
    print(json.dumps(res_eval7.json(), indent=2, ensure_ascii=False))

if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    escenario_a()
    escenario_b()
