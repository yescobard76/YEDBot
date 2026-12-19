# Validación sintética del bootstrap iid y estacionario

**Fecha:** 2026-11-27  
**Naturaleza:** simulación sintética read-only. No usa datos de mercado, no ejecuta backtest/forward/replay, no toca el 8765, su config, la DB ni H1.  
**Funciones validadas:** `bootstrap_iid` y `bootstrap_stationary` de `reports/autoloop/trade_level_stationary_20261126.py` (se importan, no se reimplementan).  
**Salida machine-readable:** `reports/autoloop/bootstrap_synthetic_coverage_power_20261127.json`

## 0. Diseño

- **α:** 0,05; IC95 % percentil de dos colas para la **media**.
- **Media conocida:** μ=0,30 para cobertura y potencia.
- **H0 de potencia:** μ=0; se rechaza si el IC95 % excluye 0.
- **Tamaño:** μ=0, solo n=120.
- **n:** 48 (tamaño de los brazos), 120 y 362 (sesiones).
- **Métodos:** iid; estacionario Politis–Romano con media de bloque 5 (primario) y 10 (sensibilidad).
- **Réplicas:** 200/200/100 para μ=0,30 según n; 200 para μ=0 a n=120.
- **Remuestras por réplica:** 400. El error Monte Carlo se reporta como SE binomial.

**Procesos:**

1. **iid:** N(μ, 1).
2. **AR(1):** φ=0,60, innovación sd=sqrt(1−φ²), marginal sd=1; burn-in 500.
3. **Bloques:** intercepto aleatorio por bloque de 12 con sd 0,80 + ruido N(0, 0,60²); marginal sd≈1.

## 1. Cobertura, potencia y tamaño

| n | Proceso | Método | Cobertura μ=0,30 | SE MC | Potencia μ=0,30 | Tamaño μ=0 | Ancho medio IC |
|---:|---|---|---:|---:|---:|---:|---:|
| 48 | iid N(μ, 1) | iid | 95,0 % | 1,5 % | 54,5 % | n/a | 0,549 |
| 48 | iid N(μ, 1) | estacionario L=5 | 85,5 % | 2,5 % | 61,5 % | n/a | 0,500 |
| 48 | iid N(μ, 1) | estacionario L=10 | 87,5 % | 2,3 % | 66,5 % | n/a | 0,451 |
| 48 | AR(1) φ=0,60 | iid | 67,0 % | 3,3 % | 59,5 % | n/a | 0,532 |
| 48 | AR(1) φ=0,60 | estacionario L=5 | 83,5 % | 2,6 % | 41,0 % | n/a | 0,775 |
| 48 | AR(1) φ=0,60 | estacionario L=10 | 77,5 % | 2,9 % | 51,5 % | n/a | 0,718 |
| 48 | bloques L=12 | iid | 49,0 % | 3,5 % | 67,0 % | n/a | 0,490 |
| 48 | bloques L=12 | estacionario L=5 | 61,0 % | 3,5 % | 53,0 % | n/a | 0,808 |
| 48 | bloques L=12 | estacionario L=10 | 71,0 % | 3,2 % | 40,5 % | n/a | 0,864 |
| 120 | iid N(μ, 1) | iid | 96,0 % | 1,4 % | 89,0 % | 4,0 % | 0,353 |
| 120 | iid N(μ, 1) | estacionario L=5 | 91,5 % | 2,0 % | 90,0 % | 10,0 % | 0,343 |
| 120 | iid N(μ, 1) | estacionario L=10 | 91,5 % | 2,0 % | 90,0 % | 11,5 % | 0,321 |
| 120 | AR(1) φ=0,60 | iid | 65,0 % | 3,4 % | 72,5 % | 37,5 % | 0,343 |
| 120 | AR(1) φ=0,60 | estacionario L=5 | 84,0 % | 2,6 % | 56,0 % | 13,0 % | 0,549 |
| 120 | AR(1) φ=0,60 | estacionario L=10 | 83,0 % | 2,7 % | 50,5 % | 13,5 % | 0,557 |
| 120 | bloques L=12 | iid | 48,5 % | 3,5 % | 71,5 % | 53,0 % | 0,344 |
| 120 | bloques L=12 | estacionario L=5 | 75,0 % | 3,1 % | 49,0 % | 16,0 % | 0,619 |
| 120 | bloques L=12 | estacionario L=10 | 77,5 % | 2,9 % | 38,5 % | 20,5 % | 0,704 |
| 362 | iid N(μ, 1) | iid | 98,0 % | 1,4 % | 100,0 % | n/a | 0,204 |
| 362 | iid N(μ, 1) | estacionario L=5 | 96,0 % | 2,0 % | 100,0 % | n/a | 0,202 |
| 362 | iid N(μ, 1) | estacionario L=10 | 95,0 % | 2,2 % | 100,0 % | n/a | 0,195 |
| 362 | AR(1) φ=0,60 | iid | 68,0 % | 4,7 % | 98,0 % | n/a | 0,200 |
| 362 | AR(1) φ=0,60 | estacionario L=5 | 90,0 % | 3,0 % | 89,0 % | n/a | 0,339 |
| 362 | AR(1) φ=0,60 | estacionario L=10 | 90,0 % | 3,0 % | 85,0 % | n/a | 0,350 |
| 362 | bloques L=12 | iid | 47,0 % | 5,0 % | 94,0 % | n/a | 0,200 |
| 362 | bloques L=12 | estacionario L=5 | 80,0 % | 4,0 % | 72,0 % | n/a | 0,402 |
| 362 | bloques L=12 | estacionario L=10 | 87,0 % | 3,4 % | 65,0 % | n/a | 0,443 |

## 2. Resumen a n=120

### iid

| Método | Cobertura IC95 | SE MC | Potencia μ=0,30 | Tamaño μ=0 | Ancho medio |
|---|---:|---:|---:|---:|---:|
| iid | 96,0 % | 1,4 % | 89,0 % | 4,0 % | 0,353 |
| estacionario L=5 | 91,5 % | 2,0 % | 90,0 % | 10,0 % | 0,343 |
| estacionario L=10 | 91,5 % | 2,0 % | 90,0 % | 11,5 % | 0,321 |

### AR(1) φ=0,60

| Método | Cobertura IC95 | SE MC | Potencia μ=0,30 | Tamaño μ=0 | Ancho medio |
|---|---:|---:|---:|---:|---:|
| iid | 65,0 % | 3,4 % | 72,5 % | 37,5 % | 0,343 |
| estacionario L=5 | 84,0 % | 2,6 % | 56,0 % | 13,0 % | 0,549 |
| estacionario L=10 | 83,0 % | 2,7 % | 50,5 % | 13,5 % | 0,557 |

### Bloques L=12

| Método | Cobertura IC95 | SE MC | Potencia μ=0,30 | Tamaño μ=0 | Ancho medio |
|---|---:|---:|---:|---:|---:|
| iid | 48,5 % | 3,5 % | 71,5 % | 53,0 % | 0,344 |
| estacionario L=5 | 75,0 % | 3,1 % | 49,0 % | 16,0 % | 0,619 |
| estacionario L=10 | 77,5 % | 2,9 % | 38,5 % | 20,5 % | 0,704 |

## 3. Resultados y veredicto

### 3.1 iid

- **Bajo iid, el bootstrap iid está calibrado:** n=120 cobertura 96,0 % (SE 1,4 %), tamaño 4,0 %; n=48 cobertura 95,0 %; n=362 98,0 %. Pasa la prueba bajo su propio modelo.
- **Bajo dependencia, el bootstrap iid no es válido:** AR(1) n=120 cobertura 65,0 % y tamaño 37,5 %; bloques L=12 cobertura 48,5 % y tamaño 53,0 %. A n=362 baja a 68,0 % y 47,0 %. El IC es demasiado estrecho y los falsos positivos son masivos.

### 3.2 Estacionario

- **AR(1):** L=5 n=120 cobertura 84,0 % (SE 2,6 %), tamaño 13,0 %; L=10 83,0 % y tamaño 13,5 %. A n=362, L=5 90,0 % y L=10 90,0 %. Mejora mucho frente al iid, pero **no alcanza el 95 %**.
- **Bloques L=12:** L=5 n=120 cobertura 75,0 % y tamaño 16,0 %; L=10 77,5 % y tamaño 20,5 %. A n=362, L=5 80,0 % y L=10 87,0 %; a n=48, L=5 61,0 % y L=10 71,0 %. **L=10 no corrige la cobertura y empeora el tamaño** en este diseño.
- **Bajo iid, el estacionario también sufre en muestra pequeña:** n=48, L=5 85,5 % y L=10 87,5 %; n=120, L=5 91,5 % y L=10 91,5 %; n=362, L=5 96,0 %. El L=5 primario **subcubre a 43–48 operaciones incluso bajo iid**.
- **Potencia:** con μ=0,30 a n=120, iid/iid 89,0 %; AR(1) iid 72,5 % vs L=5 56,0 %; bloques iid 71,5 % vs L=5 49,0 %. A n=362, AR(1) L=5 89,0 % y bloques L=5 72,0 %. La “potencia” del iid bajo dependencia está inflada por su tamaño de 37,5 %/53,0 %; no es potencia válida.

### 3.3 Veredicto

**El bootstrap iid es válido solo bajo iid. El estacionario L=5/L=10 mejora la cobertura bajo AR(1) y bloques, pero no la lleva al 95 % nominal en este diseño; y a 43–48 operaciones el L=5 ya subcubre bajo iid. Por tanto, los p/IC estacionarios del informe son aproximados y potencialmente anti-conservadores, no una cobertura nominal garantizada.**

La conclusión de no promover los brazos con p>0,05 no cambia. Pero el p centrado 0,0450 de `min_stop` L=5 y el 0,0468 de `excl_1130` L=10 **no deben tratarse como evidencia robusta**: son sensibilidades nominales sobre un IC que, bajo dependencia fuerte, no tiene cobertura del 95 %.

## 4. Limitaciones

- Series sintéticas gaussianas; no replican colas, heterocedasticidad ni saltos del mercado.
- n=48/120/362 y μ=0,30 son un diseño de sensibilidad, no una calibración exacta de cada brazo.
- 200/200/100 réplicas para μ=0,30 según n, 200 para μ=0 a n=120; 400 remuestras por réplica. El error Monte Carlo se reporta; no desaparece con más remuestras.
- No se valida el bootstrap de **sesiones** (`bootstrap_session`/`block_bootstrap`), solo iid y estacionario trade-level, que es lo solicitado.

## 5. Reproducir

```bash
cd reports/autoloop
python bootstrap_synthetic_validation_20261127.py
python bootstrap_synthetic_validation_20261127.py --check
sha256sum -c bootstrap_synthetic_coverage_power_20261127.json.sha256
sha256sum -c BOOTSTRAP_SYNTHETIC_COVERAGE_POWER_20261127.md.sha256
```
