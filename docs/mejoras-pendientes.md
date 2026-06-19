# Mejoras pendientes (ideas)

Lista de features que valdría la pena agregar al motor, ordenadas por impacto.
Solo la **#3 (validación post-descarga)** viene detallada paso a paso; el resto
son notas para retomar después.

---

## Pendientes (resumen)

| # | Idea | Impacto | Esfuerzo | Notas |
|---|------|---------|----------|-------|
| 1 | **Notificaciones al fallar** (Telegram/email) | Alto | Bajo | Gratis. Telegram = bot + `requests.post`. Email = `smtplib` + contraseña de aplicación. Avisa sin tener que revisar logs. |
| 2 | **Historial de corridas en BD** (tabla `sync_runs`) | Alto | Medio | `run_id, fecha, catalogo, estado, filas, duración`. Auditoría consultable con SQL. Aprovecha los `run_id` ya existentes. |
| 3 | **Validación post-descarga (magic bytes)** | Medio | Bajo | ✅ Detallada abajo. Detecta páginas HTML de error disfrazadas de XLSX. |
| 4 | **Correr uno o varios catálogos desde CLI** | Medio | Bajo | ✅ Detallada abajo. Reprocesar solo el que falló sin esperar a los 13. |
| 5 | **Reintentos con backoff en descargas** | Medio | Bajo | Los servidores oficiales se caen seguido; 2-3 reintentos evitan fallar por un timeout pasajero. |
| 6 | **Exit codes correctos para cron** | Medio | Trivial | `exit(1)` si hubo fallos → cron/systemd puede alertar. |
| 7 | **Tests de `sanitizer.py`** | Medio | Medio | Los parsers de edad/sexo son lógica pura; se rompen en silencio. |
| 8 | **Métricas de resumen por corrida** | Bajo | Bajo | "loinc: 98.234 filas, +120 nuevas, ~15 actualizadas". |
| 9 | **Reporte HTML/markdown de la última corrida** | Bajo | Medio | Versión "bonita" del auditor. |

---

## #3 — Validación post-descarga (magic bytes) — paso a paso

**Problema que resuelve:** los servidores oficiales (GOBSI/CSG) a veces responden
con una página HTML de error pero con código `200 OK`. Hoy ese HTML se guarda como
si fuera un `.xlsx` y revienta más adelante en el parseo con un error confuso.
La idea es revisar los **primeros bytes** del archivo apenas se descarga: cada
formato tiene una "firma" fija al inicio.

Firmas (magic bytes) por formato:

| Formato | Primeros bytes | Por qué |
|---------|----------------|---------|
| `.xlsx`, `.xlsm`, `.zip` | `PK\x03\x04` | Todos son ZIP por dentro |
| `.xls` | `\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1` | Formato antiguo OLE2 de Excel |
| `.csv` | *(texto, sin firma fija)* | Solo se verifica que NO empiece como HTML |

**Archivo a modificar:** `helpers/extractor.py`

### 3.1 — Agrega la tabla de firmas (arriba, después de `_DOMINIOS_SSL_RELAJADO`)

```python
# Firma (magic bytes) esperada al inicio de cada formato.
# Sirve para detectar páginas HTML de error guardadas como si fueran datos.
_FIRMAS = {
    ".xlsx": b"PK\x03\x04",
    ".xlsm": b"PK\x03\x04",
    ".zip":  b"PK\x03\x04",
    ".xls":  b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1",
}
```

### 3.2 — Agrega la función validadora (puedes ponerla debajo de `descargar_archivo`)

```python
def archivo_valido(ruta: str) -> bool:
    """Verifica que el archivo descargado tenga la firma esperada según su
    extensión. Devuelve False si parece una respuesta HTML de error u otra cosa."""
    ext = os.path.splitext(ruta)[1].lower()

    try:
        with open(ruta, "rb") as f:
            cabecera = f.read(8)  # con 8 bytes basta para todas las firmas
    except OSError as e:
        log.error(f"No se pudo leer {ruta} para validar: {e}")
        return False

    # Detecta HTML disfrazado (sirve para cualquier formato, incluido .csv)
    inicio = cabecera.lstrip().lower()
    if inicio.startswith((b"<!doctype", b"<html", b"<?xml", b"<")):
        log.error(f"{ruta} parece HTML/error, no un archivo de datos")
        return False

    firma = _FIRMAS.get(ext)
    if firma and not cabecera.startswith(firma):
        log.error(f"{ruta} no tiene la firma esperada para {ext}")
        return False

    return True  # .csv u otros sin firma definida pasan si no son HTML
```

### 3.3 — Llama a la validación dentro de `descargar_archivo`

En `descargar_archivo`, **busca** el bloque que termina la descarga con éxito:

```python
        log.info(f"Archivo guardado en {destino}")
        return True
```

y **reemplázalo** por:

```python
        if not archivo_valido(destino):
            os.remove(destino)  # borra el archivo corrupto/HTML
            return False

        log.info(f"Archivo guardado en {destino}")
        return True
```

> Con esto, si la descarga trae basura, la función devuelve `False` igual que
> cuando falla la red. El `sincronizador.py` ya maneja ese `False`: loguea
> `[catalogo:descarga] Sincronizacion fallida`, lo agrega a `fallidos` y sigue
> con el siguiente catálogo. **No hay que tocar `sincronizador.py`.**

### 3.4 — Cómo probarlo

1. **Caso bueno:** corre el motor normal; los catálogos válidos deben pasar igual.
2. **Caso malo (simulado):** crea a mano un archivo de prueba con HTML y verifica
   que `archivo_valido()` lo rechace:

   ```bash
   python -c "from helpers.extractor import archivo_valido; open('x.xlsx','w').write('<html>error</html>'); print(archivo_valido('x.xlsx'))"
   # Debe imprimir: False
   ```

   (luego borra `x.xlsx`)

---

## #4 — Correr uno o varios catálogos desde CLI — paso a paso

**Problema que resuelve:** hoy `cargar_catalogos.py` procesa **todos** los catálogos.
Si solo falla `loinc` (ej. credenciales caducadas) y lo arreglas, tienes que correr
los 13 otra vez para reintentar ese uno. Con una flag puedes reprocesar solo el que
falló: `python scripts/cargar_catalogos.py -c loinc`.

**Idea:** pasar una lista opcional de claves desde la CLI hasta el loop que recorre
los catálogos, y saltarse las que no estén en esa lista.

**Archivos a modificar:** `scripts/sincronizador.py` y `scripts/cargar_catalogos.py`

### 4.1 — `sincronizador.py`: aceptar la lista de catálogos a procesar

**Busca** la firma de la función:

```python
def sincronizar_en_disco(directorio_base: str) -> list[str]:
```

y **cámbiala** por (agrega el parámetro `solo`):

```python
def sincronizar_en_disco(directorio_base: str, solo: list[str] | None = None) -> list[str]:
```

> `solo=None` significa "procesa todos" (el comportamiento actual no cambia).

### 4.2 — `sincronizador.py`: filtrar dentro del loop

**Busca** el inicio del loop:

```python
    for clave, url in URLS_CATALOGOS.items():
        if clave in _OMITIR_DESCARGA:
            log.info(f"Omitiendo descarga de {clave}")
            continue
```

y **agrega** el filtro justo al entrar al loop:

```python
    for clave, url in URLS_CATALOGOS.items():
        if solo and clave not in solo:
            continue   # con --catalogo, salta los que no pediste
        if clave in _OMITIR_DESCARGA:
            log.info(f"Omitiendo descarga de {clave}")
            continue
```

### 4.3 — `cargar_catalogos.py`: pasar la lista al orquestador

**Busca** la firma del orquestador:

```python
def orquestador(carpeta: str = "descargas") -> None:
```

**cámbiala** por:

```python
def orquestador(carpeta: str = "descargas", solo: list[str] | None = None) -> None:
```

Y dentro, **busca** la llamada:

```python
    archivos_modificados = sincronizar_en_disco(carpeta)
```

**cámbiala** por:

```python
    archivos_modificados = sincronizar_en_disco(carpeta, solo)
```

### 4.4 — `cargar_catalogos.py`: leer la flag desde la terminal

**Busca** el bloque final:

```python
if __name__ == "__main__":
    orquestador()
```

y **reemplázalo** por:

```python
if __name__ == "__main__":
    import argparse
    from data.constants import URLS_CATALOGOS

    p = argparse.ArgumentParser(description="Actualiza los catálogos de salud")
    p.add_argument(
        "--catalogo", "-c",
        nargs="+",                       # acepta uno o varios: -c loinc clues
        help="Procesa solo estos catálogos (por defecto: todos)",
    )
    args = p.parse_args()

    # Avisa si escribiste mal alguna clave, en vez de ignorarla en silencio
    if args.catalogo:
        desconocidos = [c for c in args.catalogo if c not in URLS_CATALOGOS]
        if desconocidos:
            log.error(f"Catálogos desconocidos: {desconocidos}")
            log.info(f"Disponibles: {list(URLS_CATALOGOS)}")
            sys.exit(1)

    orquestador(solo=args.catalogo)
```

### 4.5 — Cómo se usa

```bash
python scripts/cargar_catalogos.py                  # todos (igual que antes)
python scripts/cargar_catalogos.py -c loinc         # solo loinc
python scripts/cargar_catalogos.py -c loinc clues   # loinc y clues
python scripts/cargar_catalogos.py --catalogo medicamentos
```

Las claves válidas son las de `data/constants.py` (`diagnosticos`, `cif`,
`procedimiento`, `clues`, `codigo_postal`, `entidad_federativa`,
`formacion_academica`, `lenguas_indigenas`, `localidades`, `municipio`,
`nacionalidades`, `religion`, `medicamentos`, `loinc`).

> **Ojo:** sigue respetando la comparación de hashes. Si el catálogo no cambió y
> su tabla ya tiene datos, no hará nada aunque lo pidas con `-c`. Si quieres
> forzar la recarga aun sin cambios, eso sería una flag aparte `--force`
> (ver nota abajo).

### 4.6 *(opcional)* — Flag `--force` para recargar aunque no haya cambios

Si además quieres ignorar la comparación de hashes (útil para "recarga esto sí o sí"),
habría que propagar un `forzar=True` por el mismo camino (`orquestador` →
`sincronizar_en_disco`) y, en la rama de "sin cambios", tratar el catálogo como
pendiente. Es un paso más; lo dejo anotado por si lo quieres después.

---

## Notas

- La validación (#3) es **barata**: lee solo 8 bytes, no carga el archivo entero.
- Si en el futuro agregas otro formato (ej. `.xlsb`), basta con sumar su firma a `_FIRMAS`.
- Para el `.csv` no hay firma fija (es texto), por eso solo se descarta si parece HTML.
- La flag `--catalogo` (#4) combina muy bien con el **auditor**: corres
  `python -m scripts.auditor --resumen`, ves qué falló, y reprocesas solo eso con `-c`.
