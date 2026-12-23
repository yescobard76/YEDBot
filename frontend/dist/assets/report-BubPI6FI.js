import{F as O,d as F,n as y,p as D,f as E,g as N,U as k,J as G,i as H}from"./index-DXFqUv6B.js";const B=500,Y=2e3;function i(t){return String(t??"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;")}function I(t){let n=1/0,o=-1/0;for(const a of t)Number.isFinite(a.entry_ts)&&(n=Math.min(n,a.entry_ts)),Number.isFinite(a.exit_ts)&&(o=Math.max(o,a.exit_ts));return Number.isFinite(n)&&Number.isFinite(o)?{from:n,to:o}:null}function Z(t,n,o){if(!((o??t.length)>t.length)){const d=I(t);if(d)return d}const e=n.equity_curve||[];if(e.length>1)return{from:e[0].ts,to:e[e.length-1].ts};const r=I(t);return r||{from:null,to:null}}function te(t=Math.floor(Date.now()/1e3),n="es"){const o=F(t).slice(0,10),a=n==="en"?"yedbot_report":"informe_yedbot";return o&&o!=="—"?`${a}_${o}.html`:`${a}.html`}async function oe(t,n=Y){const o=[];let a=0;for(let s=0;s<n;s+=B){const e=Math.min(B,n-s),r=await O.trades({...t,limit:e,offset:s}),d=(r==null?void 0:r.items)||[];if(a=Number(r==null?void 0:r.total)||0,o.push(...d),d.length<e||o.length>=a)break}return{trades:o,total:a}}function Q(t,n){const a={or_mid:"Mitad del OR",or_retracement:"Retroceso del OR",breakout_level:"Nivel de ruptura",half_leg:"Mitad de la pierna",none:"Entrada directa"}[t];return a?k(n,a):t}function U(t,n){const a={close:"Cierre de vela",touch:"Toque del nivel"}[t];return a?k(n,a):t}function J(t,n){const a={structural:"Estructural",or_mid:"Mitad del OR",atr:"ATR",confirmation:"Confirmación"}[t];return a?k(n,a):t}function V(t,n){var P;const o=(g,M)=>k(n,g,M),a=(t==null?void 0:t.settings)??{},s=a.strategy??{},e=a.risk??{},r=a.orb??{},d=a.execution??{},x=a.smt??{},l=t==null?void 0:t.session,f=t==null?void 0:t.data,$=[],c=(g,M)=>$.push({label:g,value:M});c(o("Instrumento"),String((t==null?void 0:t.instrument)||a.instrument||"MNQ"));const p=(t==null?void 0:t.reference_symbol)||a.reference_symbol,S=(t==null?void 0:t.comparison_symbol)||a.comparison_symbol;(p||S)&&c(o("Referencia / SMT"),`${p||"—"} / ${S||"—"}`),c(o("Modo"),(t==null?void 0:t.mode)==="live"?o("Live trading"):o("Paper trading"));const b=f!=null&&f.label?k(n,String(f.label)):f==null?void 0:f.kind;b&&c(o("Datos"),String(b));const z=e.initial_capital??((P=t==null?void 0:t.risk)==null?void 0:P.initial_capital);if(z!=null&&c(o("Capital inicial"),N(Number(z))),e.risk_per_trade_pct!==void 0&&c(o("Riesgo por operación"),D(Number(e.risk_per_trade_pct),1)),e.max_daily_loss_pct!==void 0&&c(o("Límite de pérdida diaria"),D(Number(e.max_daily_loss_pct),1)),e.max_trades_per_day!==void 0&&c(o("Máx. operaciones/día"),String(e.max_trades_per_day)),e.max_contracts!==void 0&&c(o("Máx. contratos"),String(e.max_contracts)),e.max_sl_ticks!==void 0&&c(o("Stop máximo (ticks)"),o("{ticks} ticks",{ticks:e.max_sl_ticks})),s.tp_rr!==void 0&&c(o("Take profit"),`${y(Number(s.tp_rr),1)} R`),s.entry_reference&&c(o("Referencia de entrada"),Q(String(s.entry_reference),n)),s.entry_trigger&&c(o("Disparador"),U(String(s.entry_trigger),n)),s.sl_mode&&c(o("Stop loss"),J(String(s.sl_mode),n)),s.confirm_tf&&c(o("Confirmación"),String(s.confirm_tf)),s.use_smt!==void 0||x.enabled!==void 0){const g=s.use_smt!==!1&&x.enabled!==!1;c(o("SMT"),o(g?"Sí":"No"))}const _=r.start||(l==null?void 0:l.or_start),R=r.end||(l==null?void 0:l.or_end);(_||R)&&c(o("Opening Range"),`${_||"—"}–${R||"—"} ET`);const h=e.trade_window_start||(l==null?void 0:l.trade_window_start),q=e.trade_window_end||(l==null?void 0:l.trade_window_end);(h||q)&&c(o("Ventana de operación"),`${h||"—"}–${q||"—"} ET`);const T=e.session_close_time||(l==null?void 0:l.close_time);if(T&&c(o("Cierre de sesión"),`${T} ET`),d.commission_per_contract_side!==void 0&&c(o("Comisión"),o("{value} por contrato y lado",{value:N(Number(d.commission_per_contract_side))})),d.slippage_ticks!==void 0){const g=Number(d.slippage_ticks);c(o("Slippage"),o(g===1?"{ticks} tick":"{ticks} ticks",{ticks:g}))}const w=r.timezone||(l==null?void 0:l.timezone);return w&&c(o("Zona horaria"),String(w)),$}function W(t,n){const o=(u,v)=>k(n,u,v);if(t.length<2)return`<p class="empty">${i(o("Sin curva de equidad todavía. Se dibuja cuando hay operaciones cerradas."))}</p>`;const a=760,s=230,e=68,r=14,d=14,x=28,l=a-e-r,f=s-d-x,$=t.map(u=>u.equity),c=Math.min(...$),p=Math.max(...$),S=p-c||Math.abs(p)||1,b=u=>e+u/(t.length-1)*l,z=u=>d+(1-(u-c)/S)*f,_=t.map((u,v)=>[b(v),z(u.equity)]),R=_.map(([u,v],A)=>`${A===0?"M":"L"}${u.toFixed(1)},${v.toFixed(1)}`).join(" "),h=(d+f).toFixed(1),q=`${R} L${b(t.length-1).toFixed(1)},${h} L${e},${h} Z`,T=t[t.length-1].equity>=t[0].equity,w=T?"#0f8a5f":"#c53030",P=T?"rgba(15, 138, 95, 0.12)":"rgba(197, 48, 48, 0.10)",g=[0,.5,1].map(u=>{const v=d+u*f,A=p-u*S;return`<line x1="${e}" y1="${v.toFixed(1)}" x2="${a-r}" y2="${v.toFixed(1)}" stroke="#e2e8f0" stroke-width="1"/><text x="${e-8}" y="${(v+3).toFixed(1)}" text-anchor="end" class="axis">${i(N(A,0))}</text>`}).join(""),M=F(t[0].ts).slice(0,10),C=F(t[t.length-1].ts).slice(0,10),j=_[_.length-1],m=N(t[0].equity),L=N(t[t.length-1].equity);return`<svg viewBox="0 0 ${a} ${s}" width="100%" role="img" aria-label="${i(o("Curva de equidad de {count} puntos",{count:t.length}))}">`+g+`<path d="${q}" fill="${P}"/><path d="${R}" fill="none" stroke="${w}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/><circle cx="${j[0].toFixed(1)}" cy="${j[1].toFixed(1)}" r="3.5" fill="${w}"/><text x="${e}" y="${s-8}" class="axis">${i(M)}</text><text x="${a-r}" y="${s-8}" text-anchor="end" class="axis">${i(C)}</text></svg><div class="chart-foot"><span>${i(o("Inicio: {value}",{value:m}))}</span><span>${i(o("Final: {value}",{value:L}))}</span></div>`}function X(t,n,o){const a=(r,d)=>k(o,r,d);if(!t.length)return`<p class="empty">${i(a("Sin operaciones en este periodo."))}</p>`;const s=t.map(r=>{const d=r.direction==="long"?a("Larga"):a("Corta"),x=r.pnl>0?"pos":r.pnl<0?"neg":"",l=r.r_multiple>0?"pos":r.r_multiple<0?"neg":"",[f,$]=F(r.exit_ts).replace(" ET","").split(" ");return`<tr><td class="mono"><div>${i(f)}</div><div class="time">${i($)}</div></td><td>${i(r.symbol)}</td><td>${i(d)}</td><td class="num">${i(r.qty)}</td><td class="num mono">${i(y(r.entry_price))}</td><td class="num mono">${i(y(r.exit_price))}</td><td class="num mono ${x}">${i(E(r.pnl))}</td><td class="num mono ${l}">${i(y(r.r_multiple))}</td><td class="num mono">${i(G(r.duration_sec))}</td><td>${i(r.signal_type)}</td><td>${i(H(r.exit_reason,o))}</td></tr>`}).join(""),e=n>t.length?`<p class="note">${i(a("Se muestran las {shown} operaciones más recientes de {total}.",{shown:t.length,total:n}))}</p>`:"";return`<div class="table-wrap"><table><thead><tr><th>${i(a("Salida (ET)"))}</th><th>${i(a("Instrumento"))}</th><th>${i(a("Dirección"))}</th><th class="num">${i(a("Cant."))}</th><th class="num">${i(a("Entrada"))}</th><th class="num">${i(a("Salida"))}</th><th class="num">${i(a("Resultado"))}</th><th class="num">R</th><th class="num">${i(a("Duración"))}</th><th>${i(a("Señal"))}</th><th>${i(a("Motivo de salida"))}</th></tr></thead><tbody>${s}</tbody></table></div>${e}`}const K=`
:root { color-scheme: light; }
* { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
html { background: #f1f5f9; }
body {
  margin: 0;
  padding: 28px 16px 40px;
  background: #f1f5f9;
  color: #0f172a;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  font-size: 13px;
  line-height: 1.45;
}
.report {
  max-width: 900px;
  margin: 0 auto;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 30px 34px 26px;
  box-shadow: 0 10px 30px rgba(15, 23, 42, 0.06);
}
.head { display: flex; justify-content: space-between; gap: 24px; align-items: flex-start; padding-bottom: 18px; border-bottom: 2px solid #0f172a; }
.kicker { margin: 0 0 4px; font-size: 10px; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase; color: #2563eb; }
h1 { margin: 0; font-size: 26px; line-height: 1.15; letter-spacing: -0.02em; }
.sub { margin: 6px 0 0; color: #475569; font-size: 12.5px; }
.meta { margin: 0; display: grid; gap: 6px; text-align: right; font-size: 11px; }
.meta dt { color: #64748b; font-size: 9.5px; text-transform: uppercase; letter-spacing: 0.08em; }
.meta dd { margin: 0; font-weight: 600; font-variant-numeric: tabular-nums; }
.warn { margin-top: 16px; padding: 10px 12px; border: 1px solid #f59e0b; border-radius: 8px; background: #fffbeb; color: #78350f; font-size: 11.5px; }
section { margin-top: 24px; }
h2 { margin: 0 0 10px; font-size: 13px; letter-spacing: 0.04em; text-transform: uppercase; color: #334155; }
h2 .count { margin-left: 6px; font-size: 11px; font-weight: 600; color: #64748b; text-transform: none; letter-spacing: 0; }
.metrics { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; }
.metric { border: 1px solid #e2e8f0; border-radius: 8px; padding: 9px 11px; background: #f8fafc; }
.metric .label { display: block; font-size: 9.5px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; color: #64748b; }
.metric .value { display: block; margin-top: 2px; font-size: 17px; font-weight: 700; font-variant-numeric: tabular-nums; letter-spacing: -0.01em; }
.metric .sub { display: block; margin-top: 1px; font-size: 10px; color: #64748b; }
.pos { color: #0f8a5f; }
.neg { color: #c53030; }
.chart { border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px 12px 8px; background: #ffffff; }
.chart svg { display: block; width: 100%; height: auto; }
.chart .axis { font-size: 10px; fill: #64748b; font-family: inherit; }
.chart-foot { display: flex; justify-content: space-between; gap: 12px; margin-top: 4px; padding: 0 2px; font-size: 10.5px; color: #64748b; font-variant-numeric: tabular-nums; }
.config-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 28px; border-top: 1px solid #e2e8f0; }
.config-item { display: flex; justify-content: space-between; gap: 14px; padding: 6px 0; border-bottom: 1px solid #eef2f7; font-size: 11.5px; }
.config-item span { color: #64748b; }
.config-item strong { font-weight: 600; text-align: right; font-variant-numeric: tabular-nums; }
.table-wrap { border: 1px solid #e2e8f0; border-radius: 8px; overflow: hidden; }
table { width: 100%; border-collapse: collapse; font-size: 9.5px; }
thead th { background: #f1f5f9; color: #475569; font-size: 8.5px; text-transform: uppercase; letter-spacing: 0.05em; text-align: left; padding: 6px 6px; border-bottom: 1px solid #e2e8f0; white-space: nowrap; }
tbody td { padding: 5px 6px; border-bottom: 1px solid #eef2f7; vertical-align: top; }
tbody tr:last-child td { border-bottom: 0; }
tbody tr:nth-child(even) td { background: #fafcff; }
.num { text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }
.mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 9px; }
.time { color: #64748b; }
.empty { margin: 0; padding: 16px; border: 1px dashed #cbd5e1; border-radius: 8px; color: #64748b; font-size: 11.5px; text-align: center; }
.note { margin: 6px 0 0; font-size: 10px; color: #64748b; }
footer { margin-top: 26px; padding-top: 12px; border-top: 1px solid #e2e8f0; color: #64748b; font-size: 10px; }
footer p { margin: 0 0 2px; }
@media print {
  @page { size: A4; margin: 12mm; }
  html, body { background: #ffffff; }
  body { padding: 0; font-size: 11px; }
  .report { max-width: none; border: 0; border-radius: 0; padding: 0; box-shadow: none; }
  .metrics, .chart, .config-grid { break-inside: avoid; }
  table { font-size: 8.5px; }
  thead th { padding: 4px 4px; font-size: 7.5px; white-space: normal; }
  tbody td { padding: 4px 4px; }
  .mono { font-size: 8px; }
  thead { display: table-header-group; }
  tr { break-inside: avoid; }
  h2 { break-after: avoid; }
}
@media (max-width: 640px) {
  .head { flex-direction: column; }
  .meta { text-align: left; }
  .metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .config-grid { grid-template-columns: minmax(0, 1fr); }
}
`.trim();function ne(t){const{stats:n,snapshot:o,periodLabel:a}=t,s=t.lang??"es",e=(m,L)=>k(s,m,L),r=t.generatedAt??Math.floor(Date.now()/1e3),d=[...t.trades||[]].sort((m,L)=>m.exit_ts-L.exit_ts),x=t.totalTrades??d.length,l=(t.filters||[]).filter(Boolean),f=(o==null?void 0:o.settings)??{},$=(o==null?void 0:o.instrument)||f.instrument||"MNQ",c=(o==null?void 0:o.mode)==="live"?e("Live trading"):e("Paper trading"),p=o==null?void 0:o.data,S=!!(p!=null&&p.simulated||(p==null?void 0:p.quality)==="simulated"||(p==null?void 0:p.kind)==="simulated"||(p==null?void 0:p.kind)==="synthetic"),b=Z(d,n,x),z=b.from!==null&&b.to!==null?`${F(b.from).slice(0,10)} → ${F(b.to).slice(0,10)} (ET)`:e("Sin operaciones"),_=F(r),R=n.trades===0?"—":n.profit_factor===null?"∞":y(n.profit_factor),h=m=>m>0?"pos":m<0?"neg":"",T=[{label:e("Operaciones"),value:String(n.trades),sub:e("{wins}G · {losses}P · {breakeven}PE",{wins:n.wins,losses:n.losses,breakeven:n.breakeven})},{label:e("Aciertos"),value:D(n.win_rate,1),sub:e("{wins}G / {losses}P",{wins:n.wins,losses:n.losses})},{label:e("Profit factor"),value:R,sub:e("Bruto ganado / perdido")},{label:e("Expectativa"),value:E(n.expectancy),sub:e("Por operación"),tone:h(n.expectancy)},{label:e("Beneficio neto"),value:E(n.net_profit),sub:e("Comisiones {fees}",{fees:N(n.fees)}),tone:h(n.net_profit)},{label:e("Drawdown máx."),value:D(n.max_drawdown_pct,2),sub:N(-n.max_drawdown),tone:n.max_drawdown>0?"neg":""},{label:e("Sharpe / Sortino"),value:`${n.sharpe===null?"—":y(n.sharpe)} / ${n.sortino===null?"—":y(n.sortino)}`,sub:e("Anualizado (252)")},{label:e("Promedio R"),value:y(n.avg_r),sub:e("Total {total} R",{total:y(n.total_r)}),tone:h(n.avg_r)},{label:e("Ganancia media"),value:E(n.avg_win),sub:e("Mejor {value}",{value:E(n.best_trade)}),tone:n.avg_win>0?"pos":""},{label:e("Pérdida media"),value:E(n.avg_loss),sub:e("Peor {value}",{value:E(n.worst_trade)}),tone:n.avg_loss<0?"neg":""},{label:e("Racha"),value:e("{best}G / {worst}P",{best:n.best_win_streak,worst:n.worst_loss_streak}),sub:e("Mejor ganadora / peor perdedora")},{label:e("Duración media"),value:`${Math.round((n.avg_duration_sec||0)/60)} min`,sub:e("Por operación")}].map(m=>`<div class="metric"><span class="label">${i(m.label)}</span><span class="value ${m.tone||""}">${i(m.value)}</span>`+(m.sub?`<span class="sub">${i(m.sub)}</span>`:"")+"</div>").join(""),w=V(o,s),P=w.length?`<div class="config-grid">${w.map(m=>`<div class="config-item"><span>${i(m.label)}</span><strong>${i(m.value)}</strong></div>`).join("")}</div>`:`<p class="empty">${i(e("Sin datos de configuración."))}</p>`,g=[`<div><dt>${i(e("Rango de fechas"))}</dt><dd>${i(z)}</dd></div>`,`<div><dt>${i(e("Generado"))}</dt><dd>${i(_)}</dd></div>`,...l.length?[`<div><dt>${i(e("Filtros"))}</dt><dd>${i(l.join(" · "))}</dd></div>`]:[]].join(""),M=l.length?`<p class="note">${i(e("Lista filtrada: {filters}. Las métricas de arriba corresponden al periodo seleccionado.",{filters:l.join(" · ")}))}</p>`:"",C=n.trades===0?`<p class="note">${i(e("No hay operaciones en este periodo. Las métricas están a cero."))}</p>`:"",j=S?`<div class="warn"><strong>${i(e("Datos simulados."))}</strong> ${i(e("Este informe usa el replay simulado del bot y no representa el mercado real."))}</div>`:"";return`<!doctype html>
<html lang="${s}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${i(e("Informe de rendimiento · YEDTradingBot"))}</title>
<style>${K}</style>
</head>
<body>
<main class="report">
<header class="head">
  <div>
    <p class="kicker">YEDTradingBot</p>
    <h1>${i(e("Informe de rendimiento"))}</h1>
    <p class="sub">${i($)} · ${i(c)} · ${i(e("Periodo: {period}",{period:a}))}</p>
  </div>
  <dl class="meta">${g}</dl>
</header>
${j}
<section>
  <h2>${i(e("Resumen"))}</h2>
  <div class="metrics">${T}</div>
  ${C}
</section>
<section>
  <h2>${i(e("Curva de equidad"))}</h2>
  <div class="chart">${W(n.equity_curve||[],s)}</div>
</section>
<section>
  <h2>${i(e("Configuración"))}</h2>
  ${P}
</section>
<section>
  <h2>${i(e("Operaciones"))} <span class="count">${d.length}</span></h2>
  ${M}
  ${X(d,x,s)}
</section>
<footer>
  <p>${i(e("Generado por YEDTradingBot el {date}.",{date:_}))}</p>
  <p>${i(e("Los resultados pasados no garantizan resultados futuros. Este informe no es asesoría financiera."))}</p>
</footer>
</main>
</body>
</html>
`}export{ne as b,oe as l,te as r};
