# Memo de capacidad de venue — Portfolio Margin (Binance, Bybit, OKX)

| Campo | Valor |
|---|---|
| **ID** | `MEMO-VENUE-PM-2026-12-06-01` |
| **Fecha** | 2026-12-06 |
| **Estado** | **READ-ONLY** — sin ejecución, sin órdenes, sin tocar el 8765 |
| **Pregunta** | ¿Qué venue permite que el spot haga de colateral del perp, a qué precio y con qué riesgo de liquidación? |
| **Configuración de referencia** | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` (viva, PID 16016) |
| **Fuentes** | Documentación oficial de cada venue, consultada el 2026-12-06; fecha de cada página en §10 |
| **Límite** | No se abrió cuenta ni se envió una orden. Las cifras son las publicadas, no las experimentadas |

---

## 0. Resumen ejecutivo

1. **El fallo que hay que arreglar es de ubicación de colateral, no de ratio.** En el libro sellado, el spot ganaba 31.507,43 y el perp perdía 31.513,32; el wallet del perp se quedó en −325,99 porque la plusvalía del spot no era margen. Un venue solo arregla eso si **mete el spot en la misma cuenta de riesgo**.
2. **A 50k solo lo hace Bybit UTA.** El spot entra en la UTA y cuenta como colateral si se activa «Used as Collateral» (BTC 95 % headline; 98 % hasta 150 BTC según la tabla de 2025). Binance PM estándar exige mover el BTC a la **Cross Margin wallet** (la Spot Wallet no es cuenta PM) y pide >50.000 USDT o VIP1–9; OKX PM exige **VIP3+**. Binance PM Pro queda fuera por mínimo (10M).
3. **El coste real no son las fees:** es la liquidación. Binance cobra un **1,25 % de liquidation clearance**; OKX cobra **taker + una comisión igual al margen de mantenimiento**; Bybit usa fondo de seguros sin clearance explícito. En un libro apalancado, ese coste domina cualquier diferencia de 1–2 pb en taker.

---

## 1. Método

Se comparan tres productos distintos, y hay que decirlo antes de comparar ratios:

- **Binance Portfolio Margin** (retail) y **Portfolio Margin Pro** (institucional) son productos separados, con colateral, mínimos y liquidación distintos.
- **Bybit UTA Portfolio Margin** es un modo de margen dentro de la Unified Trading Account (era UTA 2.0).
- **OKX Portfolio Margin** es un modo de margen avanzado, solo para VIP3+.

Las cifras se tomaron de la documentación oficial con la fecha que cada página declara (algunas tablas son dinámicas y no muestran fecha; se indica). Cuando una cifra no se pudo verificar en fuente oficial, se dice en §11 en vez de rellenarla.

---

## 2. El fallo, en una línea

La posición era larga 0,5409 BTC de spot y corta 0,5410 BTC de perp. Las dos patas se compensaban en PnL pero no en margen: el perp liquidó con **56.469,93 de equity** (convención del sello, wallet a cero) y un déficit de **325,99**. El problema no era el ratio de mantenimiento: era que el spot estaba en otra cuenta. Cualquier solución de venue pasa por **unificar la cuenta de riesgo**.

---

## 3. Binance

### 3.1 Portfolio Margin (estándar)

| Dimensión | Dato publicado | Fuente / fecha |
|---|---|---|
| Ratio de colateral BTC | **95,00 %** | Tabla de colateral PM, fila BTC actualizada 2025-05-08 |
| Ratio de colateral USDT | **99,99 %** | Ídem |
| Carteras que forman la cuenta PM | **Cross Margin + USDⓈ-M + COIN-M** | PM vs PM Pro, 2026-01-02; intro PM, 2026-01-05 |
| ¿Spot Wallet incluida? | **No.** El BTC debe estar en la Cross Margin wallet para contar | Se deduce del alcance de carteras; en PM Pro está explícito |
| Ratio de margen | `uniMMR = Σ equity ajustado / Σ margen de mantenimiento`; incluye `OpenLoss` | Reglas de trading PM, 2026-05-19 |
| Disparo de liquidación | **uniMMR < 105 %**; reduce-only ≤120 %; margin call ≤150 % | Liquidación PM, 2026-01-13 |
| Método | **Liquidación completa de la cuenta**, no parcial: cancela órdenes, liquida futuros (IOC), luego margen; el remanente va al **Default Fund** y después a **ADL** | Liquidación PM, 2026-01-13 |
| Mínimo | **> 50.000 USDT** de patrimonio total **o VIP1–9** | PM vs PM Pro, 2026-01-02 |
| Fees VIP0 | Spot 0,1000 / 0,1000 %; USDⓈ-M perp 0,0200 / 0,0500 % | Páginas de fees (dinámicas) |
| Coste específico | **Liquidation clearance 1,25 %** (base: nocional liquidado; confirmar en liquidation protocols) | Tabla de parámetros de perpetuos (dinámica) |

**Lectura:** arregla el fallo solo si el operador mueve el BTC a la Cross Margin wallet. No es automático y no es la Spot Wallet. Con 50.000 USDT exactos **no** se cumple el mínimo (>50.000): hay que superarlo.

### 3.2 Portfolio Margin Pro

| Dimensión | Dato publicado | Fuente / fecha |
|---|---|---|
| Colateral BTC | **100 % hasta 30M; 97,5 % 30–50M; 95 % >50M** | Colateral PM Pro, 2026-01-05 |
| Colateral USDT | **100 % hasta 50M; 99 % >50M** | Ídem |
| ¿Spot Wallet incluida? | **No** (explícito) | FAQ PM Pro, 2026-06-22 |
| Margen inicial | **Sin comprobación de margen inicial** | PM vs PM Pro, 2026-01-02 |
| Liquidación | **Completa, sin liquidación parcial**; al bajar de 105 % se liquida todo y el usuario responde del **pmLoan** | PM vs PM Pro, 2026-01-02; FAQ PM Pro, 2026-06-22 |
| Mínimo | **> 10M USDT** o VIP7–9, solicitud y contrato | Elegibilidad PM Pro, 2026-01-02 |
| Coste específico | Interés de préstamo aunque el préstamo esté compensado por futuros; interés por saldo negativo | FAQ PM Pro, 2026-06-22 |

**Lectura:** es el producto que mejor encaja con un carry de 10M+ por ratios (100 % BTC), pero **no admite spot nativo** y el `pmLoan` convierte una liquidación en deuda. Para el libro de 50k es irrelevante por mínimo.

---

## 4. Bybit — UTA Portfolio Margin

| Dimensión | Dato publicado | Fuente / fecha |
|---|---|---|
| Ratio de colateral BTC | **95 % headline**; tabla detallada 2025: **98 % 0–150 BTC**, 95 % 150–300, 90 % 300–600, 85 % 600–1.000, 80 % 1.000–2.000, 70 % >2.000 | Intro UTA, 2026-01-13; anuncio de tiers, 2025-05-20 (efectivo 2025-05-28) |
| Ratio de colateral USDT | **100 %** | Intro UTA, 2026-01-13 |
| ¿Spot como colateral? | **Sí.** La UTA incluye spot; BTC cuenta si se activa **«Used as Collateral»**. Sin activarlo, el activo «solo puede usarse para spot trading» | Intro UTA, 2026-01-13 |
| Fórmula | `Account MM Rate = MM total / (equity − haircut loss + order loss)`; en PM la equity se ajusta por el Collateral Value Ratio | Glosario UTA, 2026-08-25; cálculos PM, 2026-10-22 |
| Disparo | **MMR ≥ 100 %** | Intro UTA, 2026-01-13 |
| Método | **Liquidación parcial escalonada**: cancela órdenes (incl. TP/SL), auto-repaga, liquida categoría A y luego B hasta **MMR ≤ 90 %**. Con **MMR ≥ 160 %** toma el control del **spot y los derivados** y liquida todo | Proceso de liquidación UTA, 2026-10-15 |
| Fondo / ADL | Fondo de seguros cubre el déficit; si no alcanza, **ADL** | Bankruptcy price, 2026-08-11 |
| Mínimo | **Sin mínimo de equity publicado.** Criterio de cambio: IMR ≤100 % tras el cambio y sin órdenes/posiciones en hedge mode | Modos de margen, 2026-08-04 |
| Fees VIP0 | Spot 0,1000 / 0,1000 %; perp 0,0200 / 0,0550 % | Estructura de fees, 2026-11-20 |

**Lectura:** es el único de los tres que, a 50k, **mete el spot en la misma cuenta de riesgo sin mínimos institucionales**. La liquidación es gradual (objetivo MMR ≤90 %) y solo a partir de 160 % toma el spot: hay colchón para de-lever. Contrapartida: el ratio efectivo de BTC depende de la tabla de tiers vigente, que es dinámica.

---

## 5. OKX — Portfolio Margin

| Dimensión | Dato publicado | Fuente / fecha |
|---|---|---|
| Colateral BTC | **98 % primer tier (0–20 BTC)**, 97,5 % 20–25, 97 % 25–30, 96,5 % 30–50, 96 % 50–70, 95,5 % 70–90, **95 % 90–110 BTC**; siguientes tiers bajan | Anuncio de discount rates, 2024-07-25 |
| Colateral USDT | **100 %** | Ídem |
| ¿Spot como colateral? | **Sí, automático.** «Spot assets are automatically included in your selected risk unit for margin calculation» | PM mode, 2026-08-05 |
| Fórmula | `portfolio margin ratio = equity USD / margen requerido`; `MMR = MMR derivados + MMR préstamo`; el de derivados es la **pérdida máxima en stress test** más un cargo mínimo; `IMR = 1,3 × MMR derivados + IMR prestado` | PM mode, 2026-08-05 |
| Disparo | **MMR ≤ 100 %** | PM mode, 2026-08-05 |
| Método | **Parcial por tiers**: cancela órdenes; en PM aplica **DDH1 (hedge de stablecoin) → DDH2 (hedge dinámico) → basis hedge → reducción general**; futuros 2 tiers por paso, margen/opciones 1; liquidación total cuando futuros llegan a tier 2 y margen/opciones a tier 1 | PM mode, 2026-08-05 |
| Fondo / ADL | **Security Fund** cubre activos negativos y genera factura de bankruptcy loss; si no alcanza, **ADL** | FAQ de liquidación, 2026-10-05; Security Fund, 2026-03-24 |
| Mínimo | **VIP3 o superior** + declaración. La página actual no fija mínimo de caja; páginas antiguas mencionan >10.000 USD | PM mode, 2026-08-05; página antigua 2023-04-13 |
| Fees VIP0 | Spot 0,0800 / 0,1000 %; perp 0,0200 / 0,0500 % | Marco global de fees, efectivo 2025-11-25 |
| Coste específico | **Liquidation fee = taker + comisión igual al margen de mantenimiento** | FAQ de liquidación forzada, 2026-10-05 |

La página de PM mode declara publicación **2024-12-02** y se consultó el 2026-12-06; el Help Center la muestra con una fecha de actualización posterior. Los ratios de descuento citados son la última tabla explícita verificable.

**Lectura:** el mejor diseño de liquidación para un libro con spot (incluye el spot y hace hedges antes de vender), pero el acceso es el más restrictivo: **VIP3+**. A 50k no es alcanzable; a 10M sí.

---

## 6. Tabla comparativa

| Dimensión | Binance PM | Binance PM Pro | Bybit UTA PM | OKX PM |
|---|---|---|---|---|
| BTC colateral | 95 % | 100 % ≤30M | 98 % ≤150 BTC (headline 95 %) | 98 % ≤20 BTC |
| USDT colateral | 99,99 % | 100 % ≤50M | 100 % | 100 % |
| Spot en la cuenta de riesgo | **No** (Cross Margin wallet) | **No** | **Sí** (si se activa) | **Sí, automático** |
| Disparo | uniMMR <105 % | uniMMR <105 % | MMR ≥100 % | MMR ≤100 % |
| Liquidación | Completa | Completa + pmLoan | Parcial ≤90 %, total ≥160 % | Parcial por tiers + DDH |
| Mínimo | >50k o VIP1–9 | >10M o VIP7–9 | Sin mínimo publicado | VIP3+ |
| Clearance | 1,25 % | 1,25 % | Fondo de seguros | Taker + MM |
| Fee perp VIP0 (m/t) | 0,020/0,050 | 0,020/0,050 | 0,020/0,055 | 0,020/0,050 |

---

## 7. Lectura para el libro

| Escala | Venue que arregla el fallo | Qué falta |
|---|---|---|
| **50k** | **Bybit UTA** (spot automático) | Activar «Used as Collateral»; verificar tier de BTC vigente; asumir liquidación parcial |
| **50k en Binance** | PM estándar **solo** moviendo BTC a Cross Margin wallet | Mínimo >50k o VIP1–9; sin spot nativo; liquidación completa |
| **500k** | Bybit UTA o Binance PM (con transferencia) | OKX solo si se alcanza VIP3; Binance PM Pro sigue fuera |
| **10M+** | Los tres; PM Pro con 100 % BTC | `pmLoan` y liquidación completa en Binance; VIP3 en OKX |

**Conclusión operativa:** el venue no cambia la aritmética del carry (el techo del 4,17 %/año es de funding y capital, no de margen), pero **sí cambia si el fallo de colateral existe o no**. A 50k, Bybit UTA es la única vía que lo elimina sin mínimos institucionales; Binance lo exige por transferencia manual y OKX por VIP3. Eso convierte a Bybit en el candidato natural para reabrir el carry a escala pequeña, y a Binance PM Pro en el candidato a 10M+.

---

### 7.1 Capacidad: la aritmética que faltaba

La capacidad no es el ratio de colateral: es `equity × ratio / IMR`, y además está topada por el apalancamiento máximo del contrato. El ratio solo dice cuánto del spot cuenta como colateral; el IMR del tier dice cuánto nocional se puede abrir por unidad de colateral.

| Escala | Ratio BTC | Colateral admisible | Nocional a IMR 1 % (supuesto) | Nocional a IMR 0,5 % (supuesto) |
|---|---:|---:|---:|---:|
| Binance PM | 95 % | 0,95 × equity | 95 × equity | 190 × equity |
| Bybit UTA | 98 % (tier 1) | 0,98 × equity | 98 × equity | 196 × equity |
| OKX PM | 98 % (tier 1) | 0,98 × equity | 98 × equity | 196 × equity |
| Binance PM Pro | 100 % ≤30M | 1,00 × equity | 100 × equity | 200 × equity |

**Los IMR de la tabla son supuestos declarados, no datos verificados.** La tabla de tiers de cada contrato manda, y el apalancamiento máximo la recorta. Lo que la tabla muestra es que, a 50k, la diferencia entre 95 % y 98 % mueve 1.500 USD de colateral (3 %), no la decisión; a 10M mueve 300.000 USD, y ahí el IMR del tier pesa más que el ratio. Antes de dimensionar hay que leer el tier de riesgo del contrato, no el headline.

## 8. Coste total de propiedad

| Concepto | Binance | Bybit | OKX |
|---|---|---|---|
| Fees perp ida y vuelta (VIP0) | 7 bp | 7,5 bp | 7 bp |
| Liquidation clearance | **1,25 %** | Fondo de seguros | **Taker + MM** |
| Interés de préstamo | PM Pro: sí, aunque compensado | Auto-borrow | Interés de préstamo |
| Funding | 8 h, P2P, sin fee del venue | 8 h, P2P | 8 h, P2P |

En un libro que se liquida una vez, el clearance de Binance (1,25 %) equivale a **250 vueltas completas** de diferencia de taker con Bybit (0,5 bp por vuelta: 1,25 % / 0,005 % = 250). **La liquidación, no la fee, es el coste que hay que optimizar.**

---

## 9. Riesgos y letra pequeña

- **Tiers dinámicos.** Los ratios de BTC cambian por anuncio (Bybit 2025-05-28; OKX 2024-07-25). Un memo con fecha caduca: hay que releer la tabla antes de dimensionar.
- **«Colateral» ≠ «margen».** En los tres venues el ratio es un haircut sobre el valor; el margen de mantenimiento se calcula aparte y puede subir en stress (OKX usa pérdida máxima en stress test).
- **Liquidación completa vs parcial.** Binance PM y PM Pro liquidan la cuenta entera; Bybit y OKX son graduales. Para un carry con spot, la diferencia es la probabilidad de perder la pata spot.
- **ADL.** En los tres, si el fondo de seguros no alcanza, se reduce la posición de contrapartes rentables. No es teórico en eventos de cola.
- **Jurisdicción.** Ningún doc publica una lista completa de países; el acceso se filtra por residencia, KYC y restricciones de derivados. Binance añade restricciones MiCA para stablecoins en el EEE.
- **PM Pro `pmLoan`.** Una liquidación no cierra la deuda: el usuario responde del préstamo. Es el riesgo estructural del producto.
- **Stablecoin depeg.** USDT al 100 % en Bybit/OKX y 99,99 % en Binance PM: un depeg no se cubre con el haircut.

---

## 10. Fuentes (consultadas 2026-12-06)

**Binance**
1. PM vs PM Pro — https://www.binance.com/en/support/faq/detail/ee2d73ec5efc4cd6b75c28a9f5a31026 — act. 2026-01-02.
2. Colateral y ratios PM Pro — https://www.binance.com/en/support/faq/detail/39adee656e744a249c7e191148e3d7c6 — act. 2026-01-05.
3. Tabla de colateral PM estándar — https://www.binance.com/en/futures/trading-rules/perpetual/portfolio-margin/collateral-ratio — filas BTC/USDT 2025-05-08.
4. Reglas PM / uniMMR — https://www.binance.com/en/support/faq/detail/174861644e7049aaa64845f1db2e4376 — act. 2026-05-19.
5. Liquidación PM — https://www.binance.com/en/support/faq/detail/d0c3558829fa41eabeeaf3c32dbe1dad — act. 2026-01-13.
6. FAQ PM Pro — https://www.binance.com/en/support/faq/detail/446ce2c3357a449599c82436078b0e3b — act. 2026-06-22.
7. Elegibilidad PM Pro — https://www.binance.com/en/support/faq/detail/a7834b9bc03140728583a90bcb469144 — act. 2026-01-02.
8. Intro PM / carteras — https://www.binance.com/en/support/faq/detail/bddd924496d74ecd8820a6d95585ccee — act. 2026-01-05.

**Bybit**
9. Intro UTA / colateral — https://www.bybit.com/en/help-center/article/Introduction-to-Bybit-Unified-Trading-Account — act. 2026-01-13.
10. Collateral value ratios — https://www.bybit.com/en/help-center/article/Assets-Collateral-Value-Ratio-List-UTA — act. 2026-03-30.
11. Tiers BTC — https://announcements.bybit.com/article/update-to-uta-borrowing-collateral-value-ratio-rules-third-batch-implementation-bltec147ec6cb8c554b/ — 2025-05-20, efectivo 2025-05-28.
12. Glosario UTA — https://www.bybit.com/en/help-center/article/Glossary-Unified-Trading-Account — act. 2026-08-25.
13. Proceso de liquidación PM — https://www.bybit.com/en/help-center/article/UTA-Trading-Rules-Liquidation-Process — act. 2026-10-15.
14. Modos de margen — https://www.bybit.com/en/help-center/article/Differences-Between-the-Margin-Modes-Under-the-Unified-Trading-Account — act. 2026-08-04.
15. Cálculos PM — https://www.bybit.com/en/help-center/article/Margin-Calculations-under-Portfolio-Margin — act. 2026-10-22.
16. Bankruptcy / seguros / ADL — https://www.bybit.com/en/help-center/article/Bankruptcy-Price-Perpetual-and-Expiry-Contracts — act. 2026-08-11.
17. Fees — https://www.bybit.com/en/help-center/article/Trading-Fee-Structure — act. 2026-11-20.

**OKX**
18. PM mode — https://www.okx.com/help/portfolio-margin-mode-cross-margin-trading-risk-unit-merge — publicada 2024-12-02; consultada 2026-12-06.
19. FAQ liquidación — https://www.okx.com/help/forced-liquidation-faq — act. 2026-10-05.
20. Discount rates — https://www.okx.com/help/okx-to-change-discount-rate-rules-in-multi-currency-and-portfolio-margin — 2024-07-25.
21. Marco de fees — https://www.okx.com/help/updates-to-global-fee-framework — efectivo 2025-11-25.
22. Funding — https://www.okx.com/help/perps-funding-fee-mechanism — act. 2026-10-28.
23. ADL — https://www.okx.com/help/iv-introduction-to-auto-deleveraging-adl — act. 2026-04-13.
24. Security Fund — https://www.okx.com/help/understanding-okxs-security-fund — act. 2026-03-24.
25. Página antigua con 10k — https://www.okx.com/help/vi-multi-currency-margin-mode-vs-portfolio-margin-mode — 2023-04-13.

---

## 11. Límites y qué no se verificó

1. **Tabla viva de tiers de Bybit.** El Help Centre da 95 % headline; la tabla detallada es dinámica. La última explícita verificable es la de 2025-05-28 (98 % ≤150 BTC). Hay que releerla antes de dimensionar.
2. **Tiers vivos de OKX.** La última tabla explícita es la de 2024-07-25; los caps pueden haber cambiado.
3. **Listas de países.** Ningún venue publica una lista completa; el acceso se decide por residencia y KYC.
4. **Binance PM estándar y la Spot Wallet.** La exclusión está explícita en PM Pro; en PM estándar se deduce del alcance de carteras (Cross Margin + USDⓈ-M + COIN-M). No hay una frase única que diga «Spot Wallet excluida» para PM estándar.
5. **Fees.** Son schedules dinámicos; se citan las tasas base VIP0 y pueden variar por región y promoción (Binance muestra una promo de U-margined perp 0 maker).
6. **Nada de esto se probó con una cuenta real.** Es documentación, no experiencia operativa. Un memo con fecha caduca: revalidar antes de abrir cuenta.
