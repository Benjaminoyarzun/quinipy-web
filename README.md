# Quinipy Web

Aplicación web en desarrollo para organizar jugadas, registrar sorteos y resultados manuales, guardar participaciones y consultar estadísticas descriptivas. Los filtros y estadísticas no predicen ni garantizan resultados.

## Requisitos

- Python 3.10 o superior.
- Dependencias instaladas en un entorno virtual.

## Ejecución local en Windows

Desde la raíz del repositorio, en PowerShell:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
$env:QUINIPY_ACCESS_PASSWORD = "elige-una-clave-local"
streamlit run ui/app.py
```

La aplicación se detiene si no se configura `QUINIPY_ACCESS_PASSWORD`. No guardes esa clave en el repositorio. Antes de publicar la app, habrá que confirmar y revisar el mecanismo de autenticación adecuado.

## Persistencia

Para desarrollo local se utiliza SQLite en `data/quinipy.db`. La aplicación aplica las migraciones Alembic al iniciar. El archivo queda fuera de Git.

`DATABASE_URL` permite configurar otro motor compatible con SQLAlchemy. Para PostgreSQL:

```text
postgresql+psycopg://usuario:clave@servidor:5432/base
```

No se seleccionó proveedor, plan, región ni plataforma de despliegue. El SQLite local no configura backups automáticos y no debe considerarse un despliegue de producción. La elección de un servicio PostgreSQL administrado y su política de recuperación siguen pendientes.

## Pruebas

```powershell
python -m pytest
```

## Comportamiento implementado y límites

- Clasificación PP/PI/IP/II, sistema Tesla, filtros y estadísticas por paridad.
- Jugadas reutilizables con selección sin números duplicados y favoritos.
- Sorteos con jurisdicción inicial de Córdoba, Provincia o Ciudad. Modalidad y turno se ingresan como texto porque sus catálogos exactos aún no se definieron.
- Resultados manuales por posición. Las correcciones conservan un registro de valores anteriores.
- Participaciones con copia de los números utilizados; editar la jugada original no las modifica.
- Cada participación puede conservar importe por número, inversión total calculada, multiplicador y premio potencial informados por el usuario; no se infiere ni calcula el premio.
- Los importes aceptan coma o punto decimal, sin separadores de miles; no se impone moneda ni escala.
- Registro económico opcional: el total declarado se ajusta manualmente y los movimientos se guardan por separado. No se calcula un saldo a partir de ellos y no se presume una moneda.
- Exportación CSV; no sustituye un backup restaurable.
- No se calculan aciertos ni premios hasta definir reglas por modalidad. El multiplicador 70 del programa de consola no se aplica como una regla de pago web.

## Estructura

- `domain/`: reglas de negocio puras y validación.
- `application/`: servicios/casos de uso.
- `repositories/`: contrato de persistencia.
- `infrastructure/`: SQLAlchemy, modelos, base y migraciones.
- `ui/`: aplicación Streamlit.
- `tests/`: pruebas del dominio y servicios.
- `docs/`: análisis, arquitectura, decisiones y plan incremental.

