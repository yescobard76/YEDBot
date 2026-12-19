# Alcance oficial del carry delta-neutral — YEDBot

**ID:** `CARRY-DN-59M-20261205`  
**Estado:** OFICIAL  
**Fecha:** 2026-12-05T18:43:48Z  
**Naturaleza:** fijacion de alcance y cierre del Paso 1; no ejecuta el OOS.

## 1. Universo canonico

| Elemento | Valor |
|---|---|
| Meses | **59** (2022-01 .. 2026-11) |
| Eventos | **5.385** |
| Historicos 2022-01..2026-10 | **5.295** |
| 2026-11 | **90** |
| Ventana | `2022-01-01T00:00:00Z` .. `2026-11-30T16:00:00Z` |
| Intervalo | 8 h; marcas 00:00, 08:00 y 16:00 UTC |
| Reparto por frontera | 1.795 / 1.795 / 1.795 |

Manifiesto canonico: `reports/carry_delta_neutral_20261205/MANIFEST_CARRY_DELTA_NEUTRAL_20261205.json`
(`CARRY-DN-20261205-01`, 2 archivos, SHA-256 `4f7cdebd48703be99cee3f6f7d43045d3e1dd5a07fb80d2f659aeb431bb09408`).

Manifiesto de ejecucion: `reports/carry_full_pnl_20261205/MANIFEST_CARRY_FULL_PNL_20261205.json`
(5 archivos, SHA-256 `3e9e49695fd98db4474d993417de9ccc98a26078cb4bb48acfd1d6a921490cf8`); es un superconjunto
que agrega spot, perp y procedencias, no un universo distinto.

## 2. Normalizacion temporal

`calc_time` se normaliza al slot de 8 h UTC. El desfase maximo observado es
**31 ms**; no se rellena, desplaza ni interpola ningun slot.

## 3. Verificacion independiente del perimetro

| Comprobacion | Resultado |
|---|---|
| Meses reconciliados | **59/59** |
| Filas locales | **5385/5.385** |
| Filas de origen | **5385/5.385** |
| Duplicados | **0** |
| Faltantes | **0** |
| Huecos | **0** |
| Diferencias de tasa > 1e-12 | **0** |
| Diferencia maxima de tasa | **0.0** |
| CHECKSUM oficial de los 59 ZIP | **OK** |
| SHA-256 de los ZIP vs procedencia | **OK** |

**2026-11:** 90/90 eventos exactos; ZIP `984610400ab023b5f275c6cb8fcc748270d56738524f70809111349d462fe6d2`;
fuente `BTCUSDT-fundingRate-2026-11.zip`.

La verificacion es independiente del constructor: re-descarga los 59 ZIP primarios, contrasta el
SHA-256 con el `.CHECKSUM` oficial de Binance Vision y reconcilia fila a fila contra el CSV local.
**No es una auditoria de terceros** (`third_party_audit=NOT_PERFORMED`).

Script: `scripts/verify_carry_scope_59m_20261205.py`
(SHA-256 `45b180e765a78fd69782cc0b9e6143f935e42b0d911110d5c5b6782f6edc9e01`).
Resultado: `reports/carry_scope_20261205/VERIFICACION_INDEPENDIENTE_59M_20261205.json`
(SHA-256 `b9d0d15937925581ff566c4b093f7abbaa2986d98eadac306198281476fe990f`).

## 4. Exclusiones

- **2021:** fuera del alcance. No se importa, no se reconstruye y no se usa como referencia de datos.
- **213 archivos externos:** fuera del alcance. No forman parte del universo YEDBot ni del manifiesto canonico.
- **2026-12 y holdout:** excluidos por el pre-registro.

## 5. Inmutabilidad

No se modificaron datos, freezes, DB ni holdout; no se hicieron commits; no se ejecuto el OOS.
Este analisis no modifico specs. `POST_FREEZE_AJUSTES_20261205.md` documenta, fuera de este analisis, simplificaciones cosmeticas de los scripts vivos; `ejecutado_20261205/` conserva las copias que coinciden con el freeze.
8765 sigue intacto (PID 16016, config `1b981d24...f81c`), M2 detenido bajo A4 y la linea 0,22 cerrada.
