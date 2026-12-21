# Registro de decisiones y cuestiones abiertas

Este registro separa decisiones confirmadas por el usuario de recomendaciones técnicas y asuntos que no deben resolverse por suposición.

## Decisiones confirmadas

| Tema | Decisión |
|---|---|
| Documentación de planificación | Mantener cuatro documentos: `analysis_original.md`, `architecture.md`, `migration_plan.md` y `decisions.md` bajo `docs/`. |
| Resultados | Conservar la información posicional de cada resultado. |
| Comparación de aciertos | Pendiente hasta confirmar modalidades y condiciones. No asumir una regla común para todas. |
| Historial | Cambios de configuración posteriores no deben modificar la interpretación de registros históricos. |
| Catálogo inicial | Jurisdicciones Córdoba, Provincia y Ciudad. Los nombres exactos de modalidades y turnos por defecto aún deben confirmarse; por ahora se ingresan como texto. |
| Prioridad de persistencia | Poco mantenimiento y backups automáticos. |
| Economía | Incluir en el MVP como módulo opcional para registrar dinero declarado, ganancias/pérdidas, reinversión, retiros/ingresos y fondos informales. |
| Alcance de cuenta | La primera versión se destina a una única cuenta; no requiere registro público ni roles administrativos. |
| Protección de datos | Distinguir datos compartidos de personales; favorecer asociación de los datos personales a `user_id` si no introduce complejidad desproporcionada. |
| Resultados | Ingreso inicialmente manual, individual o por bloques; debe permitirse corregir resultados previos. |
| Estadística | Los filtros son herramientas heurísticas; no se presentarán como predicciones garantizadas. |
| MVP | Sin API automática, grupos de 15/quincenas, colaboración avanzada ni backtesting. |

## Recomendaciones técnicas pendientes de aprobación

| Tema | Recomendación | Motivo / impacto |
|---|---|---|
| Persistencia | Evaluar primero PostgreSQL administrado, sin seleccionar proveedor aún. | Adecuado para datos relacionados y uso web; backups automáticos posibles; conserva portabilidad con esquema y exportaciones estándar. |
| Separación | Dominio puro, servicios de aplicación, repositorios y adaptador de persistencia; una sola aplicación modular. | Permite probar reglas sin UI/DB y evita complejidad distribuida. |
| Snapshots | Guardar números y términos económicos en la participación, independientes de la jugada actual. | Protege la historia al editar o eliminar una jugada. |
| Datos personales | Diseñar entidades personales para poder asociarlas a `user_id` desde el principio. | Reduce una migración futura, pero no exige registro multiusuario ahora. |
| Exportación | CSV como formato inicial; confirmar si Excel es requisito y el costo de su soporte. | CSV requiere pocas dependencias y es interoperable. |
| Dinero | Usar representación decimal exacta/unidades monetarias, nunca coma flotante para importes. | Evita errores de precisión; moneda y escala aún deben acordarse. |
| Validación de backups | Probar restauraciones periódicas además de confiar en el estado del proveedor. | Una copia no verificada puede no ser recuperable. |

## Decisiones técnicas aplicadas para el MVP

Estas son decisiones de implementación para avanzar; no cierran la elección del entorno productivo:

- UI Streamlit y separación en paquetes `domain`, `application`, `repositories`, `infrastructure` y `ui`.
- SQLAlchemy con migraciones Alembic; SQLite local por defecto y `DATABASE_URL` configurable para PostgreSQL.
- La UI requiere `QUINIPY_ACCESS_PASSWORD`; se deberá revisar/autenticar de otra manera antes de un despliegue público.
- Se cargan las tres jurisdicciones acordadas. Modalidad y turno siguen como texto hasta conocer los valores por defecto.
- Cada corrección de resultado conserva el número anterior y el nuevo en un historial de revisiones.
- Los importes se parsean como `Decimal` y se almacenan en formato decimal exacto, sin fijar moneda ni escala.
- La inversión total se calcula como importe por número por cantidad seleccionada; multiplicador y premio potencial, si se ingresan, quedan marcados como declarados por el usuario y nunca se calculan.
- El total declarado se ajusta manualmente y no se recalcula desde los movimientos. Los subtotales solo agrupan importes declarados por flujo y concepto.

## Cuestiones abiertas: no inventar

### Modalidades, aciertos y premios

- ¿Cuáles son los valores exactos de modalidades y turnos para Córdoba, Provincia y Ciudad?
- ¿Cuántas posiciones tiene cada modalidad y qué representa cada posición?
- ¿Qué criterio de acierto corresponde a cada modalidad?
- ¿Qué importe, multiplicador, límite o tabla de pago corresponde a cada acierto y cómo se acredita?
- ¿Qué fuentes y procedimiento determinan que un resultado sea oficial?
- ¿Cómo se resuelve una participación cuando falta una posición, se corrige el resultado o hay información incompleta?
- ¿Qué significa “liquidar” una participación y cuándo se considera resuelta?
- El código original fija `PREMIO_MULTIPLICADOR = 70` y calcula premio potencial como importe por número multiplicado por 70, sin relación con cantidad de números. ¿Se conserva como estimación de legado, se parametriza o se excluye hasta aclarar modalidad? No reutilizar esta fórmula para cálculo real sin confirmación.

### Registro económico

- ¿Qué moneda y precisión se utilizarán?
- ¿Se registran movimientos individuales, un total ajustable o ambos?
- ¿Cómo se representan reinversión, retiro e ingreso para que no se contabilicen dos veces?
- ¿Cómo debe calcularse el total declarado y cómo se corrigen errores?
- ¿Un premio calculado permanece separado hasta que el usuario declare su cobro? (Recomendación: sí.)
- ¿Qué categorías mínimas componen “pérdida”, “ingreso” y “chanchito”?
- ¿Qué ocurre si un usuario ajusta el total sin registrar movimiento que explique el ajuste?

### Identidad, persistencia y operación

- ¿Qué mecanismo de autenticación protegerá la cuenta en producción? La variable de entorno actual es una protección inicial, no una selección de proveedor.
- ¿Qué proveedor/plan/región de PostgreSQL administrado satisface presupuesto y residencia de datos?
- ¿Qué retención, recuperación puntual y tiempo de restauración se necesitan?
- ¿Se requiere importación de CSV de la aplicación original? En caso afirmativo, ¿qué archivos se proporcionarán y cómo resolver valores faltantes?
- ¿Excel es requisito inicial o basta CSV?
- ¿La auditoría de correcciones debe incluir quién las realizó o algún otro dato adicional?
- ¿Qué hosting y dominio se usarán? La elección queda abierta hasta revisar costos, almacenamiento y autenticación.

## Fuera de alcance por ahora

- Seleccionar un proveedor de base de datos, autenticación o hosting.
- Implementar registro público, roles o colaboración multiusuario.
- Obtener resultados automáticamente.
- Definir reglas oficiales de aciertos/pagos o hacer backtesting.
- Configurar grupos de 15, quincenas y reglas de apuesta avanzadas.

## Estado de implementación

- Estructura inicial, reglas de dominio, servicios, persistencia relacional, UI Streamlit y pruebas están en desarrollo.
- La aplicación inicial no calcula aciertos ni premios.
- La conexión por defecto es SQLite local; no hay proveedor productivo ni backup automático configurados.
- Las pruebas automatizadas deben ejecutarse en un entorno Python autorizado antes de considerar validada esta versión.

## Historial de decisiones

Agregar aquí nuevas entradas con fecha, contexto, alternativas consideradas, decisión del usuario y consecuencias. No convertir una recomendación en decisión sin aprobación explícita.
