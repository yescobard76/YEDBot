import{h as A,d as R,n as h,p as F,a as z,b as T,q as B,f as I}from"./index-CKvBa5cm.js";const D=500,O=2e3;function r(e){return String(e??"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;")}function C(e){let t=1/0,o=-1/0;for(const n of e)Number.isFinite(n.entry_ts)&&(t=Math.min(t,n.entry_ts)),Number.isFinite(n.exit_ts)&&(o=Math.max(o,n.exit_ts));return Number.isFinite(t)&&Number.isFinite(o)?{from:t,to:o}:null}function G(e,t,o){if(!((o??e.length)>e.length)){const i=C(e);if(i)return i}const l=t.equity_curve||[];if(l.length>1)return{from:l[0].ts,to:l[l.length-1].ts};const c=C(e);return c||{from:null,to:null}}function J(e=Math.floor(Date.now()/1e3)){const t=R(e).slice(0,10);return t&&t!=="—"?`informe_yedbot_${t}.html`:"informe_yedbot.html"}async function K(e,t=O){const o=[];let n=0;for(let a=0;a<t;a+=D){const l=Math.min(D,t-a),c=await A.trades({...e,limit:l,offset:a}),i=(c==null?void 0:c.items)||[];if(n=Number(c==null?void 0:c.total)||0,o.push(...i),i.length<l||o.length>=n)break}return{trades:o,total:n}}function H(e){return{or_mid:"Mitad del OR",or_retracement:"Retroceso del OR",breakout_level:"Nivel de ruptura",half_leg:"Mitad de la pierna",none:"Entrada directa"}[e]||e}function Y(e){return{close:"Cierre de vela",touch:"Toque del nivel"}[e]||e}function Z(e){return{structural:"Estructural",or_mid:"Mitad del OR",atr:"ATR",confirmation:"Confirmación"}[e]||e}function Q(e){var M;const t=(e==null?void 0:e.settings)??{},o=t.strategy??{},n=t.risk??{},a=t.orb??{},l=t.execution??{},c=t.smt??{},i=e==null?void 0:e.session,m=e==null?void 0:e.data,x=[],s=(g,P)=>x.push({label:g,value:P});s("Instrumento",String((e==null?void 0:e.instrument)||t.instrument||"MNQ"));const d=(e==null?void 0:e.reference_symbol)||t.reference_symbol,y=(e==null?void 0:e.comparison_symbol)||t.comparison_symbol;(d||y)&&s("Referencia / SMT",`${d||"—"} / ${y||"—"}`),s("Modo",(e==null?void 0:e.mode)==="live"?"Live trading":"Paper trading");const u=(m==null?void 0:m.label)||(m==null?void 0:m.kind);u&&s("Datos",String(u));const v=n.initial_capital??((M=e==null?void 0:e.risk)==null?void 0:M.initial_capital);if(v!=null&&s("Capital inicial",T(Number(v))),n.risk_per_trade_pct!==void 0&&s("Riesgo por operación",F(Number(n.risk_per_trade_pct),1)),n.max_daily_loss_pct!==void 0&&s("Pérdida diaria máxima",F(Number(n.max_daily_loss_pct),1)),n.max_trades_per_day!==void 0&&s("Máx. operaciones/día",String(n.max_trades_per_day)),n.max_contracts!==void 0&&s("Máx. contratos",String(n.max_contracts)),n.max_sl_ticks!==void 0&&s("Stop máximo",`${n.max_sl_ticks} ticks`),o.tp_rr!==void 0&&s("Take Profit",`${h(Number(o.tp_rr),1)} R`),o.entry_reference&&s("Referencia de entrada",H(String(o.entry_reference))),o.entry_trigger&&s("Disparador",Y(String(o.entry_trigger))),o.sl_mode&&s("Stop Loss",Z(String(o.sl_mode))),o.confirm_tf&&s("Confirmación",String(o.confirm_tf)),o.use_smt!==void 0||c.enabled!==void 0){const g=o.use_smt!==!1&&c.enabled!==!1;s("SMT",g?"Sí":"No")}const b=a.start||(i==null?void 0:i.or_start),w=a.end||(i==null?void 0:i.or_end);(b||w)&&s("Opening Range",`${b||"—"}–${w||"—"} ET`);const _=n.trade_window_start||(i==null?void 0:i.trade_window_start),E=n.trade_window_end||(i==null?void 0:i.trade_window_end);(_||E)&&s("Ventana de trading",`${_||"—"}–${E||"—"} ET`);const k=n.session_close_time||(i==null?void 0:i.close_time);if(k&&s("Cierre de sesión",`${k} ET`),l.commission_per_contract_side!==void 0&&s("Comisión",`${T(Number(l.commission_per_contract_side))} por contrato y lado`),l.slippage_ticks!==void 0){const g=Number(l.slippage_ticks);s("Slippage",`${g} tick${g===1?"":"s"}`)}const $=a.timezone||(i==null?void 0:i.timezone);return $&&s("Zona horaria",String($)),x}function W(e){if(e.length<2)return'<p class="empty">Sin curva de equity todavía. Se dibuja cuando hay operaciones cerradas.</p>';const t=760,o=230,n=68,a=14,l=14,c=28,i=t-n-a,m=o-l-c,x=e.map(f=>f.equity),s=Math.min(...x),d=Math.max(...x),y=d-s||Math.abs(d)||1,u=f=>n+f/(e.length-1)*i,v=f=>l+(1-(f-s)/y)*m,b=e.map((f,S)=>[u(S),v(f.equity)]),w=b.map(([f,S],j)=>`${j===0?"M":"L"}${f.toFixed(1)},${S.toFixed(1)}`).join(" "),_=(l+m).toFixed(1),E=`${w} L${u(e.length-1).toFixed(1)},${_} L${n},${_} Z`,k=e[e.length-1].equity>=e[0].equity,$=k?"#0f8a5f":"#c53030",M=k?"rgba(15, 138, 95, 0.12)":"rgba(197, 48, 48, 0.10)",g=[0,.5,1].map(f=>{const S=l+f*m,j=d-f*y;return`<line x1="${n}" y1="${S.toFixed(1)}" x2="${t-a}" y2="${S.toFixed(1)}" stroke="#e2e8f0" stroke-width="1"/><text x="${n-8}" y="${(S+3).toFixed(1)}" text-anchor="end" class="axis">${r(T(j,0))}</text>`}).join(""),P=R(e[0].ts).slice(0,10),N=R(e[e.length-1].ts).slice(0,10),q=b[b.length-1],p=T(e[0].equity),L=T(e[e.length-1].equity);return`<svg viewBox="0 0 ${t} ${o}" width="100%" role="img" aria-label="Curva de equity de ${e.length} puntos">`+g+`<path d="${E}" fill="${M}"/><path d="${w}" fill="none" stroke="${$}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/><circle cx="${q[0].toFixed(1)}" cy="${q[1].toFixed(1)}" r="3.5" fill="${$}"/><text x="${n}" y="${o-8}" class="axis">${r(P)}</text><text x="${t-a}" y="${o-8}" text-anchor="end" class="axis">${r(N)}</text></svg><div class="chart-foot"><span>Inicio: ${r(p)}</span><span>Final: ${r(L)}</span></div>`}function U(e,t){if(!e.length)return'<p class="empty">Sin operaciones en este periodo.</p>';const o=e.map(a=>{const l=a.direction==="long"?"Larga":"Corta",c=a.pnl>0?"pos":a.pnl<0?"neg":"",i=a.r_multiple>0?"pos":a.r_multiple<0?"neg":"",[m,x]=R(a.exit_ts).replace(" ET","").split(" ");return`<tr><td class="mono"><div>${r(m)}</div><div class="time">${r(x)}</div></td><td>${r(a.symbol)}</td><td>${r(l)}</td><td class="num">${r(a.qty)}</td><td class="num mono">${r(h(a.entry_price))}</td><td class="num mono">${r(h(a.exit_price))}</td><td class="num mono ${c}">${r(z(a.pnl))}</td><td class="num mono ${i}">${r(h(a.r_multiple))}</td><td class="num mono">${r(B(a.duration_sec))}</td><td>${r(a.signal_type)}</td><td>${r(I(a.exit_reason))}</td></tr>`}).join(""),n=t>e.length?`<p class="note">Se muestran las ${e.length} operaciones más recientes de ${t}.</p>`:"";return`<div class="table-wrap"><table><thead><tr><th>Salida (ET)</th><th>Instrumento</th><th>Dirección</th><th class="num">Cant.</th><th class="num">Entrada</th><th class="num">Salida</th><th class="num">Resultado</th><th class="num">R</th><th class="num">Duración</th><th>Señal</th><th>Motivo de salida</th></tr></thead><tbody>${o}</tbody></table></div>${n}`}const V=`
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
`.trim();function ee(e){const{stats:t,snapshot:o,periodLabel:n}=e,a=e.generatedAt??Math.floor(Date.now()/1e3),l=[...e.trades||[]].sort((p,L)=>p.exit_ts-L.exit_ts),c=e.totalTrades??l.length,i=(e.filters||[]).filter(Boolean),m=(o==null?void 0:o.settings)??{},x=(o==null?void 0:o.instrument)||m.instrument||"MNQ",s=(o==null?void 0:o.mode)==="live"?"Live trading":"Paper trading",d=o==null?void 0:o.data,y=!!(d!=null&&d.simulated||(d==null?void 0:d.quality)==="simulated"||(d==null?void 0:d.kind)==="simulated"||(d==null?void 0:d.kind)==="synthetic"),u=G(l,t,c),v=u.from!==null&&u.to!==null?`${R(u.from).slice(0,10)} → ${R(u.to).slice(0,10)} (ET)`:"Sin operaciones",b=R(a),w=t.trades===0?"—":t.profit_factor===null?"∞":h(t.profit_factor),_=p=>p>0?"pos":p<0?"neg":"",k=[{label:"Operaciones",value:String(t.trades),sub:`${t.wins}G · ${t.losses}P · ${t.breakeven}BE`},{label:"Win rate",value:F(t.win_rate,1),sub:`${t.wins}G / ${t.losses}P`},{label:"Profit factor",value:w,sub:"Bruto ganado / perdido"},{label:"Expectativa",value:z(t.expectancy),sub:"Por operación",tone:_(t.expectancy)},{label:"Beneficio neto",value:z(t.net_profit),sub:`Comisiones ${T(t.fees)}`,tone:_(t.net_profit)},{label:"Drawdown máx.",value:F(t.max_drawdown_pct,2),sub:T(-t.max_drawdown),tone:t.max_drawdown>0?"neg":""},{label:"Sharpe / Sortino",value:`${t.sharpe===null?"—":h(t.sharpe)} / ${t.sortino===null?"—":h(t.sortino)}`,sub:"Anualizado (252)"},{label:"Promedio R",value:h(t.avg_r),sub:`Total ${h(t.total_r)} R`,tone:_(t.avg_r)},{label:"Ganancia media",value:z(t.avg_win),sub:`Mejor ${z(t.best_trade)}`,tone:t.avg_win>0?"pos":""},{label:"Pérdida media",value:z(t.avg_loss),sub:`Peor ${z(t.worst_trade)}`,tone:t.avg_loss<0?"neg":""},{label:"Racha",value:`${t.best_win_streak}G / ${t.worst_loss_streak}P`,sub:"Mejor ganadora / peor perdedora"},{label:"Duración media",value:`${Math.round((t.avg_duration_sec||0)/60)} min`,sub:"Por operación"}].map(p=>`<div class="metric"><span class="label">${r(p.label)}</span><span class="value ${p.tone||""}">${r(p.value)}</span>`+(p.sub?`<span class="sub">${r(p.sub)}</span>`:"")+"</div>").join(""),$=Q(o),M=$.length?`<div class="config-grid">${$.map(p=>`<div class="config-item"><span>${r(p.label)}</span><strong>${r(p.value)}</strong></div>`).join("")}</div>`:'<p class="empty">Sin datos de configuración.</p>',g=[`<div><dt>Rango de fechas</dt><dd>${r(v)}</dd></div>`,`<div><dt>Generado</dt><dd>${r(b)}</dd></div>`,...i.length?[`<div><dt>Filtros</dt><dd>${r(i.join(" · "))}</dd></div>`]:[]].join(""),P=i.length?`<p class="note">Lista filtrada: ${r(i.join(" · "))}. Las métricas de arriba corresponden al periodo seleccionado.</p>`:"",N=t.trades===0?'<p class="note">No hay operaciones en este periodo. Las métricas están a cero.</p>':"",q=y?'<div class="warn"><strong>Datos simulados.</strong> Este informe usa el replay simulado del bot y no representa el mercado real.</div>':"";return`<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Informe de rendimiento · YEDTradingBot</title>
<style>${V}</style>
</head>
<body>
<main class="report">
<header class="head">
  <div>
    <p class="kicker">YEDTradingBot</p>
    <h1>Informe de rendimiento</h1>
    <p class="sub">${r(x)} · ${r(s)} · Periodo: ${r(n)}</p>
  </div>
  <dl class="meta">${g}</dl>
</header>
${q}
<section>
  <h2>Resumen</h2>
  <div class="metrics">${k}</div>
  ${N}
</section>
<section>
  <h2>Curva de equity</h2>
  <div class="chart">${W(t.equity_curve||[])}</div>
</section>
<section>
  <h2>Configuración</h2>
  ${M}
</section>
<section>
  <h2>Operaciones <span class="count">${l.length}</span></h2>
  ${P}
  ${U(l,c)}
</section>
<footer>
  <p>Generado por YEDTradingBot el ${r(b)}.</p>
  <p>Los resultados pasados no garantizan resultados futuros. Este informe no es asesoría financiera.</p>
</footer>
</main>
</body>
</html>
`}export{ee as b,K as l,J as r};
