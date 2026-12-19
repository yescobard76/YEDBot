# Puerta para carteras diversificadas y confirmación ciega de 2025

**Fecha:** 2026-12-14 · **Estudio independiente.** No se tocó motor, config, DB ni colector del 8765.

**Veredicto: 2025 NO CONFIRMA.** PF neto de cartera **0,488** (0,466 con costes dobles), neto **−4.951.202 USD (−198,0R)**, DD **199,8R = 49,9 % del capital**, y solo **7 de 29 mercados** ganan. Con la regla congelada, la línea se archiva.

## 1. La puerta nueva

| Condición | Umbral | 2025 |
|---|---:|---:|
| PF neto de cartera | ≥ 1,15 | **0,488** |
| PF neto con costes dobles | > 1,10 | **0,466** |
| Drawdown máximo, en % del capital | ≤ 25 % | **49,9 %** |
| Aportación del mejor mercado | ≤ 25 % | **no aplica** (beneficio total negativo) |
| Aportación de la mejor operación | ≤ 15 % | **no aplica** (beneficio total negativo) |
| Correlación media entre mercados | < 0,30 | 0,095 |
| Mercados con dato limpio | ≥ 20 | 29 |

El tope de DD se fija en **25 % del capital** con criterio conservador: 2,5 veces el 10 % que un inversor suele tolerar y por debajo del 30-40 % que se acepta en programas de futuros apalancados. Con 1R = 25.000 USD, el tope equivale a 100R.

## 2. Aviso que va con esta puerta (sin él, esta prueba no vale)

**La puerta se cambió DESPUÉS de ver la muestra 2000-2024**, porque la puerta anterior (PF ≥ 1,335 y DD ≤ 25R) se escribió para una estrategia sola y no sirve para 29 mercados con posiciones simultáneas. La puerta nueva es de **clase** («cartera diversificada»), no de este resultado.

**La muestra 2000-2024 tampoco pasa la puerta nueva**, y se deja escrito antes de mirar 2025:

| Condición | 2000-2024 | Umbral | Resultado |
|---|---:|---:|---|
| PF neto | 1,156 | ≥ 1,15 | Sí |
| PF neto, costes dobles | 1,103 | > 1,10 | Sí |
| DD en % del capital | 159,3 % | ≤ 25 % | **No** |
| Mejor mercado | 23,3 % | ≤ 25 % | Sí |
| Mejor operación | 18,7 % | ≤ 15 % | **No** |
| Correlación media | 0,132 | < 0,30 | Sí |
| Mercados limpios | 29 | ≥ 20 | Sí |

**La prueba de que no es un apaño es 2025, y 2025 ha dicho que no.** La regla no se toca y la línea se archiva: no hay segunda ventana, ni segunda puerta, ni reoptimización.

## 3. Confirmación de 2025 (única mirada)

135 operaciones cerradas, abiertas entre el 2025-01-02 y el 2025-12-31. Serie 2000-2024 como warmup, sin posiciones heredadas: cada mercado arranca plano el 2025-01-02.

| Bloque | n | PF bruto | PF neto | Neto USD | Neto R | DD R | DD (% capital) | Acierto | Duración mediana (d) | Coste medio (%R) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **2025 base** | 135 | 0,511 | **0,488** | −4.951.202 | −198,0 | **199,8** | **49,9 %** | 30,4 % | 35 | 9,91 % |
| 2025 costes dobles | 135 | 0,511 | 0,466 | −5.285.516 | −211,4 | 212,6 | — | 29,6 % | 35 | 19,82 % |

- **Aportación por mercado:** 7 de 29 en positivo. Mejores: NQ +561.025, GC +412.565, KC +264.444, ES +153.175, CT +88.324. Peores: ZL −778.770, 6A −655.365, CL −499.030, RB −490.795, ZW −468.242.
- **Largos 68 operaciones, −963.878; cortos 67, −3.987.324.** El daño está en los cortos.
- Mejor operación: largo de GC del 2025-01-22 al 2025-05-15, **+538.265**. Peor: ZL del 2025-01-06, **−365.594**.
- El **55,6 %** de las operaciones cruzó al menos un roll; su coste está cargado.
- Correlación media 0,095: la cartera estaba diversificada y aun así perdió. El problema no es la correlación.

## 4. Verificación e identidad de la regla

- Pre-registro de esta prueba: `var/tendencia_multimercado/PRE_REGISTRO_PUERTA_CARTERA_20261214.md`, SHA-256 **`94a31760c798598d632d9c43f6f2e6183ade901ac4a3734b04c11d10ee634ea1`**; el medidor comprueba el sello antes de medir (cuadra).
- **Una sola mirada:** el medidor escribe `VENTANA_2025_ABIERTA.json` antes de abrir 2025 y aborta en cualquier ejecución posterior. 2026 no se ha descargado ni abierto.
- **La regla es la misma:** el motor `tmm_core.py` no se modificó. Huella SHA-256 del motor **`7ead3e5e244a22fc3c0ba3997d3b3f439ab88210703256dafffbfe9f4cfdd33c`**, idéntica en la muestra y en 2025 y idéntica al fichero actual. Huella de parámetros **`279d0490bb2983c69773282c7fb2a59f8ce3684fd23b3b8a7efbbb44a85c4dac`**, también idéntica. En 2025 solo se cambiaron las globales de ventana y la carpeta de datos.
- Antes de abrir 2025 se reprodujo la muestra con el mismo código y dio **1,156** de PF neto, idéntico al informe anterior.
- **Verificador independiente** desde `LIBRO_OPERACIONES_2025.csv`: 10 métricas recalculadas, **discrepancia máxima 0,0**; DD en % del capital recalculado 49,9449; integridad: 135 filas, 0 entradas o salidas fuera de 2025, 0 cantidades ≤ 0, 0 duplicadas, 29 mercados.
- Control de coherencia del informe contra los artefactos: todas las cifras existen en los JSON.

## 5. Qué NO se hizo, y por qué

El paso 5 del encargo (papel forward desde 2026) era **condicional a que 2025 confirmara**. No confirmó, así que **no se montó el forward**, no se abrió 2026 y no hay operaciones nuevas que registrar. Tampoco se reintenta: la línea queda archivada con esta evidencia.

## 6. Conclusión

**Con la puerta de cartera fijada antes de abrir 2025, la confirmación ciega falla en todo lo que importa —PF neto 0,488, DD 49,9 % del capital, 7 de 29 mercados en positivo— y la línea de tendencia Donchian 55/20 sobre 29 futuros queda archivada.**
