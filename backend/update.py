import os

path = r"d:\CURSOS\7MO\Desarrollo_we\Sistema de inscripcion\InscripcionExamen\backend\app\routers\verificacion.py"
with open(path, "r", encoding="utf-8") as f:
    lines = f.readlines()

new_lines = []
for line in lines:
    if '@router.get("/interfaz-movil")' in line:
        break
    new_lines.append(line)

with open(r"d:\CURSOS\7MO\Desarrollo_we\Sistema de inscripcion\InscripcionExamen\backend\interfaz_movil3.py", "r", encoding="utf-8") as f:
    new_lines.append(f.read())

with open(path, "w", encoding="utf-8") as f:
    f.writelines(new_lines)
