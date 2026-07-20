import sys
import os
from sqlalchemy.orm import Session
from app.database import SessionLocal, engine
from app.models.verificacion import DiccionarioDistractor, Base

# Asegurar que se creen las tablas si no existen
def init_db():
    Base.metadata.create_all(bind=engine)

DISTRACTORES_DATA = {
    "universidades": [
        "Universidad Nacional San Luis Gonzaga (UNICA)",
        "Universidad Autónoma de Ica (UAI)",
        "Universidad Tecnológica del Perú (UTP - Sede Ica)",
        "Universidad Continental (Sede Ica)",
        "Universidad Nacional de San Agustín (UNSA)",
        "Universidad Católica de Santa María (UCSM)",
        "Universidad Nacional de San Antonio Abad del Cusco (UNSAAC)",
        "Universidad Privada de Tacna (UPT)",
        "Universidad Nacional de Huancavelica (UNH)",
        "Universidad Nacional San Cristóbal de Huamanga (UNSCH)"
    ],
    "institutos": [
        "IESTP Catalina Buendía de Pecho (Ica)",
        "IESTP Chincha",
        "IESTP Pisco",
        "IESTP Nasca",
        "Zegel (Sede Ica)",
        "Senati (Sede Ica/Chincha)",
        "Sencico (Sede Ica)",
        "Instituto de Educación Superior Pedagógico Público Juan XXIII (Ica)"
    ],
    "hospitales_essalud": [
        "Hospital Augusto Hernández Mendoza (Ica)",
        "Hospital René Toche Groppo (Chincha)",
        "Hospital Ricardo Cruzado Rivarola (Nazca)",
        "Hospital Carlos Alberto Seguín Escobedo (Arequipa)",
        "Hospital Nacional Adolfo Guevara Velasco (Cusco)"
    ],
    "departamentos_peru": [
        "Ica",
        "Lima",
        "Arequipa",
        "Ayacucho",
        "Huancavelica",
        "Apurímac",
        "Cusco"
    ]
}

def seed_distractores(db: Session):
    print("Iniciando inyección de distractores geofocalizados...")
    registros_insertados = 0
    
    for categoria, valores in DISTRACTORES_DATA.items():
        for valor in valores:
            # Comprobar si ya existe para evitar duplicados
            existe = db.query(DiccionarioDistractor).filter_by(
                categoria=categoria, 
                valor_distractor=valor
            ).first()
            
            if not existe:
                nuevo_distractor = DiccionarioDistractor(
                    categoria=categoria,
                    valor_distractor=valor
                )
                db.add(nuevo_distractor)
                registros_insertados += 1
                
    if registros_insertados > 0:
        db.commit()
        print(f"Éxito: {registros_insertados} distractores insertados.")
    else:
        print("Aviso: No se insertaron nuevos distractores (ya existen).")

if __name__ == "__main__":
    init_db()
    db = SessionLocal()
    try:
        seed_distractores(db)
    finally:
        db.close()
