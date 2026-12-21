# Plan incremental de implementación

**Estado:** prototipo inicial implementado siguiendo la estructura autorizada por el usuario; aún no está validado en ejecución. No se presuponen aprobadas recomendaciones técnicas o reglas de negocio que siguen abiertas.

**Avance:** están implementadas las reglas iniciales, persistencia local, UI de los flujos principales, pruebas escritas y exportación CSV. La comprobación estática del espacio de trabajo no reporta errores, pero no se ejecutaron pytest, migraciones ni Streamlit porque no hay un entorno Python disponible y el permiso para prepararlo fue rechazado.

| Etapa | Estado |
|---|---|
| Análisis y documentos | Completada. |
| Decisiones operativas | Parcial; proveedor, autenticación de producción, modalidades/turnos y moneda pendientes. |
| Dominio y contratos | Implementados para el MVP; pruebas escritas, ejecución pendiente. |
| Entorno y persistencia | SQLite local, modelos y migración inicial implementados; ejecución y producción pendientes. |
| Reglas existentes | Migradas con pruebas de regresión escritas; ejecución pendiente. |
| Jugadas/favoritos/cuadrícula | Flujos implementados; validación visual pendiente. |
| Sorteos/resultados | Carga individual/en bloque y revisiones implementadas; validar catálogos pendientes. |
| Participaciones | Snapshots e importes declarados implementados; sin aciertos/premios automáticos. |
| Registro económico | Saldo manual y movimientos implementados; interpretación financiera final pendiente. |
| Reglas de premios | Bloqueada hasta recibir reglas confirmadas por modalidad. |
| Estadísticas | Filtros iniciales por período, jurisdicción, modalidad y posición, usando sorteos confirmados; validar en ejecución. |
| Exportación/operación | CSV implementado; backup automático y despliegue pendientes. |

## Convenciones de finalización

- Cada etapa tiene cambios pequeños y revisables.
- Las reglas existentes que se migren tienen pruebas de regresión contra el comportamiento original.
- No se calculan aciertos ni premios hasta aprobar reglas por modalidad.
- No hay cambios en el repositorio original.
- Los datos personales y compartidos quedan separados.
- Participaciones usan snapshot y no cambian al editar jugadas.
- Toda etapa que modifique persistencia incluye migración y prueba de recuperación correspondiente.

## Etapas

### 1. Documentar análisis y decisiones

- **Objetivo:** mantener el entendimiento, propuesta arquitectónica, decisiones y pendientes en documentos del repositorio.
- **Componentes:** `docs/analysis_original.md`, `docs/architecture.md`, `docs/migration_plan.md`, `docs/decisions.md`.
- **Dependencias:** revisión de README/código original y decisiones ya acordadas.
- **Finalización:** las reglas observadas, decisiones confirmadas, recomendaciones y pendientes se distinguen claramente.
- **Pruebas/verificación:** revisión de coherencia cruzada y enlaces/rutas citadas.
- **Estado:** completada con este conjunto inicial de documentos; actualizar conforme se acuerden decisiones.

### 2. Cerrar límites de MVP y decisiones operativas

- **Objetivo:** acordar autenticación de una cuenta, catálogo mínimo exacto, precisión monetaria, correcciones de resultados, exportación y política de datos legados.
- **Componentes:** `docs/decisions.md` y, tras aprobación, `docs/architecture.md`.
- **Dependencias:** etapa 1.
- **Finalización:** cada decisión necesaria para el siguiente diseño se marca como confirmada o se mantiene fuera de alcance explícitamente.
- **Pruebas/verificación:** revisión de escenarios de acceso y de consistencia de datos, sin implementar funcionalidades.

### 3. Definir modelo de dominio y contratos

- **Objetivo:** traducir jugada, sorteo, resultado, participación, snapshot y movimiento económico a un modelo conceptual aprobado.
- **Componentes previstos:** módulos de dominio y contratos de repositorio, según estructura aprobada.
- **Dependencias:** etapa 2; no requiere aún reglas de pago si se mantienen aisladas.
- **Finalización:** invariantes y límites de cada entidad documentados; un resultado posicional se puede guardar sin inferir su regla de acierto.
- **Pruebas/verificación:** casos de validación para números 00-99, cantidad 1-100, unicidad y snapshot inmutable.

### 4. Preparar entorno, app mínima y persistencia

- **Objetivo:** crear la estructura inicial, ejecutar la UI mínima y conectar la base con migraciones reproducibles.
- **Componentes previstos:** configuración, aplicación/UI, adaptador relacional, migraciones, catálogos iniciales y pruebas de integración.
- **Dependencias:** etapas 2 y 3; proveedor y entorno seleccionados por el usuario.
- **Finalización:** entorno reproducible, conexión por configuración externa, migraciones aplicables y catálogos no duplicados al reiniciar.
- **Pruebas/verificación:** build/type-check o lint disponibles, migración sobre base vacía y prueba de persistencia/lectura.

### 5. Migrar las reglas de dominio existentes

- **Objetivo:** preservar clasificación, Tesla, filtro, frecuencias y transiciones sin depender de Streamlit.
- **Componentes previstos:** módulos de dominio y tests unitarios.
- **Dependencias:** etapa 3; puede desarrollarse en paralelo con decisiones de despliegue si no modifica esquema.
- **Finalización:** resultados compatibles con reglas originales para casos representativos y extremos; nombres semánticos y entradas inválidas cubiertos.
- **Pruebas/verificación:** comparación de PP/PI/IP/II y Tesla en 00-99; filtro para valores limítrofes; listas vacías y transiciones.

### 6. Implementar jugadas, favoritos y cuadrícula

- **Objetivo:** permitir crear, editar, reutilizar, eliminar y seleccionar jugadas; administrar favoritos y visualizar números.
- **Componentes previstos:** servicios, repositorios personales y UI responsive.
- **Dependencias:** etapas 4 y 5.
- **Finalización:** una jugada admite entre 1 y 100 números distintos, puede tener nombre/notas y no está ligada a sorteo; favoritos pertenecen a la cuenta.
- **Pruebas/verificación:** validaciones, persistencia, actualización/eliminación y renderizado de estados.

### 7. Implementar sorteos y resultados posicionales

- **Objetivo:** crear sorteos compartidos y cargar/corregir resultados manualmente en forma individual o por bloque.
- **Componentes previstos:** catálogo inicial, entidades/servicios/repositorios compartidos y UI.
- **Dependencias:** etapas 4 y 5; configuración exacta de modalidades/turnos acordada.
- **Finalización:** sorteos sin resultado se mantienen pendientes; posiciones se conservan; cambiar un catálogo no reinterpreta datos existentes.
- **Pruebas/verificación:** creación, duplicados según clave acordada, carga individual/en bloque, validación de rango y corrección.
- **Pendiente:** decidir si las correcciones reemplazan el valor vigente con auditoría o generan revisiones visibles.

### 8. Implementar participaciones y snapshots

- **Objetivo:** registrar el uso opcional de una jugada en un sorteo, preservando los números y condiciones declaradas en ese momento.
- **Componentes previstos:** servicios/repositorios personales y UI de participación.
- **Dependencias:** etapas 6 y 7; estructura de condiciones económicas definida.
- **Finalización:** cambios posteriores en jugada no alteran la participación; se distinguen términos originales, cálculo pendiente y cobro declarado.
- **Pruebas/verificación:** editar/eliminar jugada de origen y comprobar que participación mantiene su snapshot; vinculación correcta al sorteo.
- **Restricción:** no calcular aciertos o premios sin reglas aprobadas por modalidad.

### 9. Implementar registro económico opcional

- **Objetivo:** registrar movimientos declarados de salida/entrada, apuestas, premios cobrados, reinversión, retiros, ajustes y fondo informal.
- **Componentes previstos:** dominio, servicio, repositorio personal y pantallas económicas.
- **Dependencias:** etapas 6 y 8; decisiones sobre moneda, precisión, categorías, ajustes y significado de totales.
- **Finalización:** usuarios pueden consultar y ajustar el total declarado sin obligación de registrar movimientos; el sistema aclara que no representa necesariamente dinero real.
- **Pruebas/verificación:** secuencias de movimientos, ajustes y relación entre premio calculado y dinero efectivamente cobrado.

### 10. Aplicar reglas de aciertos y premios aprobadas

- **Objetivo:** calcular comparación y liquidación según modalidad y condiciones confirmadas.
- **Componentes previstos:** estrategias/reglas de dominio por modalidad, persistencia de versión/regla aplicada y UI de resultados.
- **Dependencias:** etapas 7 y 8 y aprobación explícita de fórmulas y datos oficiales necesarios.
- **Finalización:** cálculo reproducible, muestra regla aplicada y no modifica snapshots históricos al cambiar reglas futuras.
- **Pruebas/verificación:** casos aprobados por el usuario para aciertos, multiplicadores, estados sin resultados, correcciones y límites.

### 11. Implementar estadísticas sobre sorteos compartidos

- **Objetivo:** consultar frecuencias y transiciones sobre historial persistido, con filtros acordados.
- **Componentes previstos:** servicios estadísticos, consultas/repositorios y UI.
- **Dependencias:** etapas 5 y 7; definición del orden, períodos y tratamiento de posiciones.
- **Finalización:** resultados reproducibles y filtros por período, jurisdicción y modalidad, siempre que esos conceptos estén definidos.
- **Pruebas/verificación:** datos de muestra con resultados conocidos y prueba de filtro/orden.

### 12. Exportación, backups, restauración y preparación de despliegue

- **Objetivo:** ofrecer salidas exportables y operación recuperable de forma sencilla.
- **Componentes previstos:** exportadores CSV y, si se aprueba, Excel; guía operativa; configuración de backup y despliegue.
- **Dependencias:** persistencia acordada y modelo de datos estabilizado.
- **Finalización:** exportación legible, backup automático configurado por el proveedor elegido, restauración ensayada y pasos documentados para despliegue.
- **Pruebas/verificación:** importar/validar una exportación de muestra, restaurar una copia en entorno no productivo y confirmar los datos recuperados.
- **No confundir:** exportación de usuario no reemplaza backups restaurables.

## Hitos de revisión

1. Aprobación de estructura/tecnologías antes de inicializar el entorno.
2. Revisión de invariantes de dominio antes de persistirlos.
3. Revisión de datos y posiciones antes de cargar resultados reales.
4. Aprobación de fórmulas por modalidad antes de activar liquidación automática.
5. Ensayo de restauración y revisión de acceso antes de publicar la app.
