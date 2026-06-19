# Comparación: borrador `mejoras?.txt` vs. esquema ya implementado

Este documento compara el **borrador de diseño** (`docs/mejoras?.txt`, en formato DBML)
contra lo que **ya está codificado** en los modelos SQLModel (`data/geografia.py`,
`data/clinico.py`, `data/demografia.py`, `data/insumos.py`).

> **Veredicto rápido:** en la mayoría de las tablas, **lo que ya tienes es igual o
> mejor** que el borrador — resuelve los problemas de claves INEGI, tipos y estructura
> que el borrador reintroduce. Migrar al `.txt` literal sería un **retroceso**. Lo único
> genuinamente valioso del borrador es la idea de **declarar las llaves foráneas (FK)**.

---

## 1. Resumen por tabla

| Catálogo | En el borrador | Ya implementado | ¿Cuál gana? |
|---|---|---|---|
| Entidad federativa | `cat_entidad_federativa` | `EntidadFederativa` → `cat_entidades_federativas` | 🟰 Empate (código usa `str`) |
| Municipios | `cat_municipios` (sin PK) | `Municipio` → `cat_municipios` | ✅ **Código** (PK `cvegeo`) |
| Localidades | `cat_localidad` | `Localidad` → `cat_localidades` | ✅ **Código** (PK `cvegeo`) |
| Código postal | `cat_codigo_postal` | `CodigoPostal` → `codigos_postales` | ✅ **Código** (estructura SEPOMEX real) |
| CLUES | `clues` | `CLUES` → `cat_establecimientos_clues` | ✅ **Código** (más campos, tipos sanos) |
| Diagnóstico | `diagnostico` | `Diagnostico` → `diagnostico` | ✅ **Código** (sin typos, `int` en edad, checks) |
| Procedimiento | `procedimientos` | `Procedimiento` → `procedimiento` | ✅ **Código** (jerarquía nullable, checks) |
| Medicamentos | `medicamentos` | `Medicamento` → `cat_medicamentos` | ✅ **Código** (+ descripción, indicaciones) |
| Formación | `Formacion` (sin PK) | `Formacion` → `formaciones` | ✅ **Código** (PK + campo `grado`) |
| Nacionalidad | `Nacionalidad` (sin PK) | `Nacionalidad` → `nacionalidades` | ✅ **Código** (PK `codigo_pais`) |
| Lenguas indígenas | `lenguas_indigenas` (sin PK) | `LenguaIndigena` → `lenguas_indigenas` | ✅ **Código** (PK `clave_lengua`) |
| Religiones | `Religiones` (`id` + `catalog_key`) | `Religion` → `religiones` | ✅ **Código** (sin `id` redundante) |
| **LOINC** | ❌ no existe | `Loinc` → `loinc` | ✅ **Solo en código** |
| CIF | ❌ no existe | TODO (comentado) | ⏳ Pendiente en ambos |

---

## 2. Diferencias clave (las que importan)

### 2.1 Geografía — el corazón del asunto

El borrador usa claves `int` sueltas como PK. Pero **las claves de INEGI solo son
únicas dentro de su padre** (el municipio `001` existe en cada estado). El código ya
resolvió esto con `cvegeo`, una clave concatenada **única a nivel nacional**:

| | Borrador | Código |
|---|---|---|
| **Municipio PK** | `catalog_key int` *(no único → truena al 2.º estado)* | `cvegeo: str` *(entidad+municipio, único)* |
| `catalog_key` | — | guardado como columna indexada (no PK) |
| **Localidad PK** | `(catalog_key, localidad)` *(insuficiente)* | `cvegeo: str` |
| **Tipos** | `int` *(pierde ceros: `01000`→`1000`)* | `str` en todas las claves |
| `municipio` único | `[unique]` *(falla: nombres se repiten)* | sin `unique` ✅ |

### 2.2 Código postal

El borrador inventa una tabla plana (`catalog_key int` + nombres de estado/municipio en
texto + códigos cruzados). El código modela la **estructura real del archivo SEPOMEX**:

- **PK compuesta** `(c_estado, c_mnpio, id_asenta_cpcons)` — la identidad real de un asentamiento.
- Campos `d_codigo`, `d_asenta`, `d_tipo_asenta`, `d_mnpio`, `d_estado`, `d_ciudad`,
  `c_oficina`, `d_zona`… — fieles al origen, no inventados.

### 2.3 Restricción de sexo / edad (diagnóstico y procedimiento)

| | Borrador | Código |
|---|---|---|
| Sexo | `enum('hombre','muker','ambos')` *(typo «muker», minúsculas)* | `RestriccionSexo` (`AMBOS/HOMBRE/MUJER`) + `CheckConstraint` |
| Edad valor | `varchar` | `Optional[int]` *(comparable numéricamente)* |
| Edad unidad | libre | `CheckConstraint` a `H/D/M/A` (`UnidadEdad`) |
| Jerarquía | `not null` | `nullable` *(los encabezados de capítulo no tienen sección)* |

> El código corrige los typos del borrador (`muker`→`MUJER`, `restricion`→`restriccion`,
> `tipo_procedimient`→`tipo_procedimiento`) y evita el `enum` nativo de Postgres usando
> `CheckConstraint`, que es más fácil de migrar.

### 2.4 Tablas informativas

- **Religiones:** el borrador tiene `id` **y** `catalog_key [pk]` (redundante). El código
  deja solo `clave_religion` como PK y **agrega los textos** `credo`/`grupo` (no solo códigos).
- **Formación:** el código agrega el campo `grado`.
- **Medicamentos:** el código agrega `descripcion` e `indicaciones`.
- **Nacionalidad / Lenguas:** el código define PK explícita (el borrador no).

---

## 3. Lo que el borrador SÍ aporta (rescatable)

No todo es descartable. Dos cosas del `.txt` valen la pena:

1. **Declarar las llaves foráneas (FK).** ⭐ *Esta es la idea valiosa.*
   Hoy los modelos usan `Field(index=True)` en `efe_key`, `municipio_key`, etc., pero
   **no declaran `foreign_key=...`** → la BD **no obliga integridad referencial** (puedes
   insertar un municipio con un `efe_key` de un estado que no existe). El borrador, con sus
   `Ref:`, apunta a esa integridad. *(Nota: puede ser intencional — `data/db.py` dice
   «TODO: Eliminar cuando NestJS gestione migraciones en producción», así que quizá las FK
   se delegan a NestJS. Vale la pena confirmarlo, no asumirlo.)*

2. **Visión de conjunto / diagrama.** El `.txt` sirve como **mapa entidad-relación**
   legible para discutir el diseño con el equipo de SIRES/NestJS, aunque no se use como
   fuente de verdad.

> ⚠️ Si se rescatan las FK del borrador, hay que **corregir sus destinos**: varias apuntan
> a columnas no-únicas o con tipo equivocado (ej. `codigo_municipio > cat_municipios.efe_key`,
> o FK `varchar → int` en CLUES). Apuntarían a las PK reales del código (`cvegeo`, etc.).

---

## 4. Lo que falta en AMBOS (el verdadero pendiente)

Mencionaste que el diseño se basaría en **esquemas** de Postgres: uno para catálogos, uno
para *tenants*, uno para configuración. **Ni el borrador ni el código modelan eso todavía** —
los dos cubren solo los catálogos.

Esa es la decisión grande que aún no está tomada:
- ¿Un esquema por tenant, o columna `tenant_id` en cada tabla?
- ¿Los catálogos (CLUES, CIE-10, etc.) se **comparten** entre todos los tenants o se duplican?
  *(Casi seguro se comparten: son catálogos nacionales.)*
- ¿La configuración va en su propio esquema (`config.*`)?

Conviene resolver esto **por separado**, porque cambia dónde viven las tablas, no su forma.

---

## 5. Impacto en el ETL (recordatorio)

Pase lo que pase con el esquema, el motor casi no se toca. El pipeline lee PKs y columnas
**en tiempo de ejecución** (`pipeline.py:34`):

```python
pk_cols = {c.name for c in tabla.primary_key.columns}
model_cols = {c.name for c in tabla.columns}
```

→ Al cambiar el esquema solo se tocan **2 lugares**:
1. Los **modelos** (`data/*.py`) — columnas, PKs, tipos, FKs.
2. El **mapeo de columnas** en `helpers/sanitizer.py` (renombres Excel → modelo).

Todo lo demás (descarga, hash SHA-256, diff, upsert `ON CONFLICT`, lotes) se adapta solo.

---

## 6. Recomendación

1. **No migres al `.txt` literal** — sería un retroceso en geografía, CP, tipos y typos.
2. **Usa el borrador como lista de deseos**, no como fuente de verdad. Lo único concreto a
   rescatar son las **FK** (con destinos corregidos) y, si acaso, conservarlo como diagrama.
3. **Prioriza la decisión de esquemas/tenants**, que es lo que ninguno de los dos resuelve y
   es lo que de verdad va a definir la arquitectura.
4. Cierra los TODO ya existentes: **CIF** (modelo comentado) y confirmar si las **FK** se
   declaran aquí o se delegan a NestJS.
