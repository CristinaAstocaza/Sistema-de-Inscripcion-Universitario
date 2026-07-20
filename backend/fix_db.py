import sys
import os

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from sqlalchemy import text
from app.database import engine

def fix_schema():
    with engine.begin() as conn:
        try:
            conn.execute(text("ALTER TABLE sesiones_verificacion ADD COLUMN foto_url VARCHAR(255);"))
            print("Columna foto_url añadida a sesiones_verificacion")
        except Exception as e:
            print(f"Error añadiendo foto_url a sesiones_verificacion (quizas ya existe): {e}")

        try:
            conn.execute(text("ALTER TABLE postulantes ADD COLUMN foto_fotocheck_url VARCHAR(255);"))
            print("Columna foto_fotocheck_url añadida a postulantes")
        except Exception as e:
            print(f"Error añadiendo foto_fotocheck_url a postulantes (quizas ya existe): {e}")

if __name__ == "__main__":
    fix_schema()
