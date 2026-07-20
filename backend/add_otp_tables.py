from app.database import engine, Base
import app.models  # Importa todos los modelos

def create_tables():
    print("Creando tablas faltantes...")
    Base.metadata.create_all(bind=engine)
    print("Tablas creadas exitosamente.")

if __name__ == "__main__":
    create_tables()
