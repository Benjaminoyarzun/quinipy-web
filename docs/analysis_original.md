# Análisis de Quinipy original

## Alcance y fuentes

Este análisis se basa en el `readme.md` y `quiniela.py` de la aplicación de consola Quinipy (versión indicada en el README: 0.1.0). La aplicación original permanece en su propio repositorio y no se modifica como parte de esta planificación.

## Resumen funcional real

La aplicación administra una sesión de consola para:

- Clasificar números del 00 al 99 por paridad de decena/unidad (PP, PI, IP, II) y por reducción Tesla (3, 6, 9 o ninguno).
- Clasificar un único `prevwin` (último ganador) y filtrar heurísticamente números según ese valor.
- Ingresar una secuencia temporal de números para calcular frecuencias por grupo y transiciones entre grupos.
- Mantener una lista de favoritos.
- Ingresar entre 1 y 100 números distintos para una jugada, con importe por número y notas.
- Mostrar una cuadrícula de 00-99 con marcas de favoritos, jugados y filtrados.
- Guardar registros semanales en CSV y favoritos en un archivo de texto.
- Recuperar desde el registro más reciente el último `prevwin` y el saldo declarado.

El programa no administra sorteos identificados por jurisdicción, modalidad, turno y fecha. Tampoco registra resultados oficiales estructurados ni enlaza una jugada con un sorteo real.

## Inventario de funciones y responsabilidades

| Función o grupo | Responsabilidad actual | Destino sugerido |
|---|---|---|
| `reducir_a_un_digito` | Suma dígitos sucesivamente hasta un dígito. | Dominio puro; conservar pruebas de casos límite. |
| `clasificar` | Valida 0-99; calcula decena, unidad, paridad y Tesla. | Dominio puro. |
| `analisis_hist_stats` | Frecuencia absoluta/relativa por paridad y matriz de transiciones en el orden ingresado. | Servicio estadístico independiente de interfaz y persistencia. |
| `filtrar_numeros` | Marca números por coincidencia de paridad, decena/unidad o grupo Tesla del `prevwin`. | Dominio puro; mantenerlo como heurística, no como pronóstico. |
| `mostrar_cuadricula` | Agrupa los 100 números y aplica formato/colores de consola. | Reemplazar la presentación; conservar datos de estado y reglas de marcado que sean útiles. |
| `nums_favoritos`, `nums_jugar` | Flujos interactivos de entrada, límites y validación de duplicados. | Validación de dominio reutilizable; interacción nueva en la UI. |
| `registrar_jugada` | Calcula importes estimados, confirma por consola y persiste fila CSV. | Separar cálculo, servicio de aplicación y repositorio; no copiar la confirmación de consola. |
| Funciones CSV | Crear CSV semanal, agregar filas, localizar el último registro con contenido y recuperar sus valores. | Importador/exportador de transición; no usar como persistencia principal web sin decisión explícita. |
| Funciones de favoritos | Leer/escribir `logs/favoritos.txt`. | Repositorio de preferencias personales. |
| `menu_principal` | Inicializar estado y coordinar los flujos de consola. | Sustituir por páginas/flujo web; no migrar el menú como lógica de negocio. |

## Reglas y cálculos observados

### Clasificación y Tesla

- La decena es `n // 10` y la unidad `n % 10`.
- PP/PI/IP/II representan la paridad de decena seguida por la de unidad.
- Tesla reduce la suma de decena y unidad a un dígito y etiqueta solo 3, 6 o 9.
- La validación de `clasificar` rechaza valores no enteros y valores fuera de 0-99.

### Estadística

- `analisis_hist_stats` cuenta frecuencias de los cuatro grupos.
- La frecuencia relativa es la proporción respecto de todos los números ingresados; para una lista vacía devuelve cero para cada grupo.
- La transición se cuenta entre elementos consecutivos, en el orden recibido. No hay ordenamiento cronológico ni persistencia del historial ingresado por la opción de análisis: `datos_guardados` vive solo durante la sesión.

### Filtro heurístico

Para el `prevwin`, el filtro marca cada número de 0 a 99 si se cumple cualquiera de estas condiciones:

1. Tiene el mismo grupo de paridad.
2. Comparte decena o unidad.
3. El `prevwin` tiene Tesla 3, 6 o 9 y el número comparte ese grupo Tesla.

El código lo describe como “menos probable”, pero no estima probabilidades ni ofrece garantía predictiva. La web debe conservar la advertencia estadística del README.

### Registro de jugadas e importes

- La inversión es `apuesta_por_num * cantnums`.
- El premio potencial se calcula como `apuesta_por_num * 70`, independiente de `cantnums`.
- Los saldos estimados se calculan como saldo declarado menos inversión, y ese resultado más el premio potencial para el escenario “gana”.
- El saldo no se actualiza al guardar el registro. El usuario puede corregir manualmente el valor al registrar otra jugada.
- La fórmula del premio y su aplicación a una modalidad real no están definidas en el proyecto. El valor 70 es una constante del código original, no una regla universal ni un importe cobrado.
- El parámetro `cantnums` y la longitud de `jugados` se reciben por separado; aunque la interfaz normalmente los hace coincidir, la función no lo valida por sí sola.

## Persistencia actual

- Los CSV se guardan bajo `logs/` con nombres `jugadas_<año>_semana_<semana>.csv`.
- Cada fila guarda fecha, hora, `prevwin`, saldo declarado de entrada, importe por número, cantidad, inversión, premio potencial, saldos estimados, números jugados, favoritos, cantidad de números filtrados y notas.
- La recuperación busca archivos por nombre en orden lexicográfico inverso y selecciona el primero que tenga filas; toma su última fila.
- El saldo recuperado convierte el valor leído a `int(float(...))`; ante un valor no interpretable usa cero. El `prevwin` inválido se recupera como `None`.
- Los favoritos se guardan aparte en `logs/favoritos.txt`, separados por punto y coma.
- Un archivo de favoritos ilegible o mal formado produce un aviso y una lista vacía. La carga del historial no es una base histórica de sorteos.
- No se observan copias de seguridad, exportación Excel, restauración, migraciones de esquema ni controles de concurrencia.

## Dependencias

- Python 3.8 o superior, según el README.
- `colorama` para colores de terminal; el código contempla que no esté instalado con una salida sin color.
- CSV, archivos y demás operaciones usan biblioteca estándar de Python.
- No se detectan servicios externos ni API de resultados.

## Clasificación para Quinipy Web

### Existente y reutilizable

- Validación de números 00-99.
- Reducción de dígitos, paridad y grupos Tesla.
- Filtros heurísticos con la misma lógica, sujetos a pruebas de regresión.
- Frecuencias y transiciones por paridad.
- Reglas de selección de números sin duplicados y favoritos.
- Multiplicador 70 como dato observado del sistema legado, sin asumir que define el pago de una modalidad.

### Existente, pero necesita adaptación

- Entrada de listas históricas: actualmente temporal y sin metadatos de sorteo.
- Cuadrícula: conservar estados, reconstruir la interfaz responsive.
- Registro CSV: mapear campos útiles y decidir si se importa; diseñar entidades persistentes para el futuro.
- Recuperación de estado y favoritos: convertirlos en datos personales con persistencia.
- Jugada: hoy es un registro de una operación; en el nuevo modelo es una selección reutilizable sin sorteo asociado.

### Nuevo para la web

- Sorteos compartidos identificados por jurisdicción, modalidad, turno y fecha.
- Resultados ingresados individualmente o en bloque, conservando posiciones y permitiendo corrección.
- Participaciones asociadas a sorteos con instantánea de números y condiciones usadas.
- Separación entre cálculo potencial y premio efectivamente cobrado.
- Registro económico opcional de movimientos declarados.
- Exportación, backups y recuperación administrable.
- Asociación de información personal a una cuenta, con camino de evolución a varios usuarios.

### Fuera del MVP acordado

- Alta pública de usuarios, roles administrativos y colaboración avanzada.
- Obtención automática de resultados.
- Grupos de 15, quincenas y multiplicadores configurables avanzados.
- Backtesting.

## Riesgos de migración que deben preservarse

- No reinterpretar la heurística como probabilidad real.
- No tratar `saldo_in` como saldo bancario o dinero efectivamente disponible.
- No declarar cobrado un premio potencial o calculado.
- No aplicar el multiplicador 70 a modalidades sin reglas confirmadas.
- Mantener separados la jugada reutilizable y el snapshot de una participación.
- No inferir jurisdicción, modalidad, turno, fecha o posición de una fila CSV cuando no está almacenada.
- Hacer una importación de CSV explícita, con validación y reporte de filas no importables, si se decide migrar datos existentes.
