# Arquitectura propuesta

**Estado:** prototipo en implementación; la selección de proveedor y despliegue sigue abierta.

## Objetivos

- Entregar una primera versión web simple y usable en móviles.
- Mantener la lógica de negocio independiente de Streamlit o cualquier UI.
- Aislar el acceso a datos detrás de repositorios.
- Separar datos compartidos de datos privados de la cuenta.
- Preservar snapshots de participación y datos posicionales.
- Permitir pruebas de dominio sin servicios externos.
- Facilitar backups, exportación y migración sin adoptar una arquitectura distribuida.

## Componentes y responsabilidades

```text
Interfaz web (Streamlit)
    -> Servicios de aplicación
        -> Dominio (reglas, entidades y validaciones)
        -> Puertos/repositorios
            -> Adaptador SQLAlchemy (SQLite local / PostgreSQL configurable)
```

### Interfaz

- Presenta flujos de jugadas, favoritos, sorteos, participaciones, estadísticas y movimientos.
- Valida formato para orientar al usuario, pero delega reglas a dominio/servicios.
- No contiene cálculos de premios, filtros ni consultas de negocio complejas.
- Muestra estados pendientes, errores de validación y confirmaciones de forma explícita.

La UI inicial se implementa en Streamlit, tecnología considerada para el proyecto y elegida para avanzar con una primera versión práctica. La autenticación de la única cuenta usa una clave de entorno como protección inicial; esto no define una plataforma de identidad para un despliegue público.

### Dominio

Funciones puras y entidades con reglas que no dependen de Streamlit, SQL o el proveedor:

- Números, clasificación, reducción y filtros existentes.
- Validaciones de jugadas y snapshots.
- Reglas estadísticas descriptivas.
- Conceptos de sorteo, resultado posicional, participación y movimiento económico.
- Reglas de comparación/acierto solo cuando se definan por modalidad.

### Servicios de aplicación

Orquestan casos de uso sin ser propietarios de la interfaz ni del motor de base de datos:

- Crear/editar/eliminar jugadas.
- Gestionar favoritos.
- Crear sorteos y cargar/corregir resultados.
- Registrar una participación copiando números y condiciones del momento.
- Consultar resultados/estadísticas.
- Registrar movimientos económicos declarados.
- Importar/exportar datos cuando se apruebe su alcance.

### Repositorios y persistencia

Los repositorios traducen entidades a almacenamiento y evitan filtrar detalles SQL al dominio. La implementación usa SQLAlchemy y migraciones Alembic, con SQLite como almacenamiento local de desarrollo y soporte de conexión a PostgreSQL. No se selecciona proveedor ni despliegue. No se recomienda introducir microservicios ni múltiples bases para el MVP.

### Datos compartidos y personales

**Compartidos:** jurisdicciones, modalidades, turnos, sorteos y resultados.

**Personales:** jugadas, favoritos, preferencias, notas privadas, participaciones y movimientos económicos.

La aplicación empieza para una sola cuenta. Se recomienda que las entidades personales puedan asociarse a `user_id` desde su diseño, pero el mecanismo de autenticación, aprovisionamiento de esa cuenta y el alcance de aislamiento deben acordarse antes de exponer la aplicación en Internet.

## Modelo conceptual inicial

Los nombres son conceptos de dominio, no un esquema SQL aprobado:

- **Jugada:** nombre opcional, notas y selección de 1 a 100 números distintos. No pertenece a un sorteo y puede editarse o eliminarse.
- **Sorteo:** jurisdicción, modalidad, turno, fecha y estado pendiente/completado. Se cargan Córdoba, Provincia y Ciudad; modalidad y turno se capturan como texto mientras se confirman los catálogos/valores por defecto.
- **Resultado:** números vinculados a posiciones explícitas. Ingreso individual o en bloque y corrección manual. Debe conservar suficiente contexto para que cambios posteriores de catálogo/configuración no reinterpreten el pasado.
- **Participación:** referencia a un sorteo y snapshot de números, importe por número, inversión total derivada y términos declarados al momento del registro. El multiplicador y el premio potencial, si se ingresan, son valores declarados por el usuario, no calculados. Editar la jugada no altera la participación.
- **Movimiento económico:** entrada, salida o movimiento interno declarado, concepto/categoría y vínculo opcional a una participación. Los subtotales agrupan importes declarados; no calculan un saldo neto ni determinan si un premio fue cobrado.

Un snapshot representa hechos usados históricamente, no una vista dinámica de la jugada o del catálogo actual. Las correcciones de resultados conservan el valor previo en un historial. No existe aún un versionado de reglas de premio, ya que las reglas no están definidas.

## Aciertos, premios y liquidación

No implementar una fórmula de aciertos o pago hasta confirmar cada modalidad. El modelo debe guardar resultados en posiciones y permitir estrategias de comparación diferentes, sin forzar que todas las modalidades compartan la misma regla.

Separar como estados/datos distintos:

1. Condiciones declaradas al crear la participación.
2. Resultado oficial ingresado.
3. Aciertos/premio calculado cuando la regla esté aprobada.
4. Importe efectivamente cobrado declarado por el usuario.
5. Movimientos de dinero posteriores.

La corrección de un resultado no cambia la configuración histórica o snapshot de la participación. La implementación conserva el valor anterior y el nuevo en un registro de revisiones. Queda por definir si ese registro debe incluir quién realizó el cambio.

## Estadísticas

- Reutilizar las fórmulas originales de paridad y transiciones con pruebas de regresión.
- Consultar resultados compartidos mediante servicios/repositorios.
- Incorporar filtros temporales, de jurisdicción y modalidad cuando sus valores estén definidos.
- Incluir en las consultas estadísticas solo sorteos que el usuario haya confirmado como completos y filtrar por una posición concreta.
- Mantener clara la diferencia entre estadísticas descriptivas y predicciones.
- La definición de orden temporal y tratamiento de posiciones para estadísticas nuevas requiere decisión de dominio.

## Persistencia: comparación y recomendación

| Alternativa | Mantenimiento / operación | Backups y recuperación | Exportación y migración | Adecuación al despliegue web |
|---|---|---|---|---|
| PostgreSQL administrado | Poco mantenimiento del motor; costo y operación dependen del servicio. | Puede ofrecer backups automáticos y recuperación puntual; hay que confirmar retención, RPO/RTO y practicar restauraciones. | SQL y CSV ampliamente soportados; buen equilibrio de portabilidad. | Buena para múltiples procesos y acceso concurrente; requiere gestionar secretos y conectividad. |
| SQLite local | Muy simple y económico para desarrollo o uso local de proceso único. | Copia del archivo sencilla, pero la aplicación/hosting debe asegurar almacenamiento persistente y backups consistentes. | Fácil exportación; migrable, aunque hay diferencias de tipos y concurrencia frente a PostgreSQL. | Menos adecuada si el hosting es efímero, hay varias réplicas o varios escritores. |
| CSV/Excel como almacenamiento principal | Mínimo al inicio, pero crece el trabajo manual de integridad, edición y concurrencia. | Copia manual posible; la recuperación y consistencia dependen de procesos propios. | Formato accesible, pero débil como fuente autoritativa con relaciones e historial. | No recomendada como base principal para la aplicación web. Sí es útil para exportar e importar. |
| Servicio de datos administrado con APIs propietarias | Puede simplificar autenticación y operación, pero añade conceptos específicos del proveedor. | Depende de capacidades y límites del servicio; hay que verificar restauración real. | Exportable si ofrece formatos estándar; puede generar dependencia de APIs y funciones propietarias. | Puede ser adecuado, sujeto a comparar costos, backups, límites y salida futura. |

**Recomendación técnica:** usar PostgreSQL administrado como posible base de producción, sin seleccionar proveedor. Mantener esquema y migraciones estándar, evitar características propietarias innecesarias y ofrecer CSV como exportación. Confirmar costos, política automática de backup, restauración puntual, disponibilidad regional, límites, privacidad y mecanismo de migración antes de contratar.

Las copias de seguridad no reemplazan la exportación del usuario; la exportación tampoco reemplaza un backup restaurable. Ambos deben verificarse.

## Propuesta de carpetas

Estructura inicial deliberadamente pequeña; no implica crear todos los directorios desde el primer cambio:

```text
quinipy_web/
  domain/             # Entidades, reglas puras y validaciones
  application/        # Casos de uso y coordinación
  repositories/       # Contratos/puertos para leer y guardar
  infrastructure/    # PostgreSQL, migraciones, configuración y exportación
  ui/                 # Páginas y componentes Streamlit
tests/
  domain/
  application/
  integration/
docs/
```

Si el tamaño inicial no justifica paquetes separados, se puede empezar con pocos módulos bien delimitados y dividirlos cuando el crecimiento lo requiera. Evitar abstracciones no usadas.

## Calidad, seguridad y operación

- Pruebas unitarias para reglas puras; integración para repositorios/migraciones; flujos UI solo para comportamientos de usuario críticos.
- Validar entradas en dominio y reportar errores; no reemplazar fallas de persistencia por resultados vacíos silenciosos.
- No guardar secretos en el repositorio; configuración sensible por entorno.
- Acordar autenticación antes del despliegue público, incluso con una sola cuenta.
- Backups automáticos con retención acordada y restauraciones ensayadas.
- Exportación personal y exportación de datos compartidos deben respetar permisos.
- Guardar dinero en unidades monetarias exactas (no coma flotante) es recomendación de implementación a validar al definir precisión/moneda.

## Decisiones aún abiertas

- Proveedor de identidad para proteger la cuenta si se publica; hoy se exige una clave por variable de entorno.
- Proveedor, región, costo, retención y recuperación de PostgreSQL administrado.
- Valores exactos de modalidades y turnos del catálogo inicial.
- Moneda y categorías/reglas para el registro económico declarado.
- Formato de exportación Excel y política de importación del CSV legado.
- Política de backups automáticos para el entorno de producción.
