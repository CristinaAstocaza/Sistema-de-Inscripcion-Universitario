import psycopg2

def run_migration():
    # Cadena de conexión estática tomada de la config
    DATABASE_URL = "postgresql://postgres:adminUTP@localhost:5432/inscripcion_admin"
    
    try:
        conn = psycopg2.connect(DATABASE_URL)
        conn.autocommit = True
        cursor = conn.cursor()
        
        # Verificar si la columna existe antes de añadirla para evitar errores
        cursor.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='documentos' and column_name='estado_documento';
        """)
        if not cursor.fetchone():
            print("Agregando columna estado_documento...")
            cursor.execute("ALTER TABLE documentos ADD COLUMN estado_documento VARCHAR(50) DEFAULT 'Pendiente' NOT NULL;")
        else:
            print("La columna estado_documento ya existe.")
            
        cursor.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='documentos' and column_name='observacion';
        """)
        if not cursor.fetchone():
            print("Agregando columna observacion...")
            cursor.execute("ALTER TABLE documentos ADD COLUMN observacion TEXT;")
        else:
            print("La columna observacion ya existe.")
            
        print("Migración completada con éxito.")
        
    except Exception as e:
        print(f"Error durante la migración: {e}")
    finally:
        if 'conn' in locals() and conn:
            conn.close()

if __name__ == "__main__":
    run_migration()
