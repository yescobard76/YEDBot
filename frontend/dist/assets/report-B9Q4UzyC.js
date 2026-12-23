<<<<<<<< HEAD:frontend/dist/assets/report-DT8AGCYz.js
import{B as I,d as F,n as y,p as D,f as E,g as P,O as k,F as G,i as H}from"./index-Cz3L9Qge.js";const A=500,Y=2e3;function i(e){return String(e??"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;")}function O(e){let o=1/0,n=-1/0;for(const a of e)Number.isFinite(a.entry_ts)&&(o=Math.min(o,a.entry_ts)),Number.isFinite(a.exit_ts)&&(n=Math.max(n,a.exit_ts));return Number.isFinite(o)&&Number.isFinite(n)?{from:o,to:n}:null}function Z(e,o,n){if(!((n??e.length)>e.length)){const d=O(e);if(d)return d}const t=o.equity_curve||[];if(t.length>1)return{from:t[0].ts,to:t[t.length-1].ts};const r=O(e);return r||{from:null,to:null}}function te(e=Math.floor(Date.now()/1e3),o="es"){const n=F(e).slice(0,10),a=o==="en"?"yedbot_report":"informe_yedbot";return n&&n!=="—"?`${a}_${n}.html`:`${a}.html`}async function oe(e,o=Y){const n=[];let a=0;for(let s=0;s<o;s+=A){const t=Math.min(A,o-s),r=await I.trades({...e,limit:t,offset:s}),d=(r==null?void 0:r.items)||[];if(a=Number(r==null?void 0:r.total)||0,n.push(...d),d.length<t||n.length>=a)break}return{trades:n,total:a}}function Q(e,o){const a={or_mid:"Mitad del OR",or_retracement:"Retroceso del OR",breakout_level:"Nivel de ruptura",half_leg:"Mitad de la pierna",none:"Entrada directa"}[e];return a?k(o,a):e}function W(e,o){const a={close:"Cierre de vela",touch:"Toque del nivel"}[e];return a?k(o,a):e}function U(e,o){const a={structural:"Estructural",or_mid:"Mitad del OR",atr:"ATR",confirmation:"Confirmación"}[e];return a?k(o,a):e}function V(e,o){var N;const n=(g,M)=>k(o,g,M),a=(e==null?void 0:e.settings)??{},s=a.strategy??{},t=a.risk??{},r=a.orb??{},d=a.execution??{},x=a.smt??{},l=e==null?void 0:e.session,f=e==null?void 0:e.data,$=[],c=(g,M)=>$.push({label:g,value:M});c(n("Instrumento"),String((e==null?void 0:e.instrument)||a.instrument||"MNQ"));const p=(e==null?void 0:e.reference_symbol)||a.reference_symbol,S=(e==null?void 0:e.comparison_symbol)||a.comparison_symbol;(p||S)&&c(n("Referencia / SMT"),`${p||"—"} / ${S||"—"}`),c(n("Modo"),(e==null?void 0:e.mode)==="live"?n("Live trading"):n("Paper trading"));const b=f!=null&&f.label?k(o,String(f.label)):f==null?void 0:f.kind;b&&c(n("Datos"),String(b));const z=t.initial_capital??((N=e==null?void 0:e.risk)==null?void 0:N.initial_capital);if(z!=null&&c(n("Capital inicial"),P(Number(z))),t.risk_per_trade_pct!==void 0&&c(n("Riesgo por operación"),D(Number(t.risk_per_trade_pct),1)),t.max_daily_loss_pct!==void 0&&c(n("Pérdida diaria máxima"),D(Number(t.max_daily_loss_pct),1)),t.max_trades_per_day!==void 0&&c(n("Máx. operaciones/día"),String(t.max_trades_per_day)),t.max_contracts!==void 0&&c(n("Máx. contratos"),String(t.max_contracts)),t.max_sl_ticks!==void 0&&c(n("Stop máximo"),n("{ticks} ticks",{ticks:t.max_sl_ticks})),s.tp_rr!==void 0&&c("Take Profit",`${y(Number(s.tp_rr),1)} R`),s.entry_reference&&c(n("Referencia de entrada"),Q(String(s.entry_reference),o)),s.entry_trigger&&c(n("Disparador"),W(String(s.entry_trigger),o)),s.sl_mode&&c("Stop Loss",U(String(s.sl_mode),o)),s.confirm_tf&&c(n("Confirmación"),String(s.confirm_tf)),s.use_smt!==void 0||x.enabled!==void 0){const g=s.use_smt!==!1&&x.enabled!==!1;c("SMT",n(g?"Sí":"No"))}const _=r.start||(l==null?void 0:l.or_start),R=r.end||(l==null?void 0:l.or_end);(_||R)&&c("Opening Range",`${_||"—"}–${R||"—"} ET`);const h=t.trade_window_start||(l==null?void 0:l.trade_window_start),q=t.trade_window_end||(l==null?void 0:l.trade_window_end);(h||q)&&c(n("Ventana de trading"),`${h||"—"}–${q||"—"} ET`);const T=t.session_close_time||(l==null?void 0:l.close_time);if(T&&c(n("Cierre de sesión"),`${T} ET`),d.commission_per_contract_side!==void 0&&c(n("Comisión"),n("{value} por contrato y lado",{value:P(Number(d.commission_per_contract_side))})),d.slippage_ticks!==void 0){const g=Number(d.slippage_ticks);c("Slippage",n(g===1?"{ticks} tick":"{ticks} ticks",{ticks:g}))}const w=r.timezone||(l==null?void 0:l.timezone);return w&&c(n("Zona horaria"),String(w)),$}function X(e,o){const n=(u,v)=>k(o,u,v);if(e.length<2)return`<p class="empty">${i(n("Sin curva de equity todavía. Se dibuja cuando hay operaciones cerradas."))}</p>`;const a=760,s=230,t=68,r=14,d=14,x=28,l=a-t-r,f=s-d-x,$=e.map(u=>u.equity),c=Math.min(...$),p=Math.max(...$),S=p-c||Math.abs(p)||1,b=u=>t+u/(e.length-1)*l,z=u=>d+(1-(u-c)/S)*f,_=e.map((u,v)=>[b(v),z(u.equity)]),R=_.map(([u,v],B)=>`${B===0?"M":"L"}${u.toFixed(1)},${v.toFixed(1)}`).join(" "),h=(d+f).toFixed(1),q=`${R} L${b(e.length-1).toFixed(1)},${h} L${t},${h} Z`,T=e[e.length-1].equity>=e[0].equity,w=T?"#0f8a5f":"#c53030",N=T?"rgba(15, 138, 95, 0.12)":"rgba(197, 48, 48, 0.10)",g=[0,.5,1].map(u=>{const v=d+u*f,B=p-u*S;return`<line x1="${t}" y1="${v.toFixed(1)}" x2="${a-r}" y2="${v.toFixed(1)}" stroke="#e2e8f0" stroke-width="1"/><text x="${t-8}" y="${(v+3).toFixed(1)}" text-anchor="end" class="axis">${i(P(B,0))}</text>`}).join(""),M=F(e[0].ts).slice(0,10),C=F(e[e.length-1].ts).slice(0,10),j=_[_.length-1],m=P(e[0].equity),L=P(e[e.length-1].equity);return`<svg viewBox="0 0 ${a} ${s}" width="100%" role="img" aria-label="${i(n("Curva de equity de {count} puntos",{count:e.length}))}">`+g+`<path d="${q}" fill="${N}"/><path d="${R}" fill="none" stroke="${w}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/><circle cx="${j[0].toFixed(1)}" cy="${j[1].toFixed(1)}" r="3.5" fill="${w}"/><text x="${t}" y="${s-8}" class="axis">${i(M)}</text><text x="${a-r}" y="${s-8}" text-anchor="end" class="axis">${i(C)}</text></svg><div class="chart-foot"><span>${i(n("Inicio: {value}",{value:m}))}</span><span>${i(n("Final: {value}",{value:L}))}</span></div>`}function J(e,o,n){const a=(r,d)=>k(n,r,d);if(!e.length)return`<p class="empty">${i(a("Sin operaciones en este periodo."))}</p>`;const s=e.map(r=>{const d=r.direction==="long"?a("Larga"):a("Corta"),x=r.pnl>0?"pos":r.pnl<0?"neg":"",l=r.r_multiple>0?"pos":r.r_multiple<0?"neg":"",[f,$]=F(r.exit_ts).replace(" ET","").split(" ");return`<tr><td class="mono"><div>${i(f)}</div><div class="time">${i($)}</div></td><td>${i(r.symbol)}</td><td>${i(d)}</td><td class="num">${i(r.qty)}</td><td class="num mono">${i(y(r.entry_price))}</td><td class="num mono">${i(y(r.exit_price))}</td><td class="num mono ${x}">${i(E(r.pnl))}</td><td class="num mono ${l}">${i(y(r.r_multiple))}</td><td class="num mono">${i(G(r.duration_sec))}</td><td>${i(r.signal_type)}</td><td>${i(H(r.exit_reason,n))}</td></tr>`}).join(""),t=o>e.length?`<p class="note">${i(a("Se muestran las {shown} operaciones más recientes de {total}.",{shown:e.length,total:o}))}</p>`:"";return`<div class="table-wrap"><table><thead><tr><th>${i(a("Salida (ET)"))}</th><th>${i(a("Instrumento"))}</th><th>${i(a("Dirección"))}</th><th class="num">${i(a("Cant."))}</th><th class="num">${i(a("Entrada"))}</th><th class="num">${i(a("Salida"))}</th><th class="num">${i(a("Resultado"))}</th><th class="num">R</th><th class="num">${i(a("Duración"))}</th><th>${i(a("Señal"))}</th><th>${i(a("Motivo de salida"))}</th></tr></thead><tbody>${s}</tbody></table></div>${t}`}const K=`
========
import{i as O,d as P,n as y,p as D,b as E,f as F,z as k,s as G,g as H}from"./index-D00VtJ3x.js";const B=500,Y=2e3;function i(e){return String(e??"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;")}function I(e){let o=1/0,n=-1/0;for(const a of e)Number.isFinite(a.entry_ts)&&(o=Math.min(o,a.entry_ts)),Number.isFinite(a.exit_ts)&&(n=Math.max(n,a.exit_ts));return Number.isFinite(o)&&Number.isFinite(n)?{from:o,to:n}:null}function Z(e,o,n){if(!((n??e.length)>e.length)){const d=I(e);if(d)return d}const t=o.equity_curve||[];if(t.length>1)return{from:t[0].ts,to:t[t.length-1].ts};const r=I(e);return r||{from:null,to:null}}function te(e=Math.floor(Date.now()/1e3),o="es"){const n=P(e).slice(0,10),a=o==="en"?"yedbot_report":"informe_yedbot";return n&&n!=="—"?`${a}_${n}.html`:`${a}.html`}async function oe(e,o=Y){const n=[];let a=0;for(let s=0;s<o;s+=B){const t=Math.min(B,o-s),r=await O.trades({...e,limit:t,offset:s}),d=(r==null?void 0:r.items)||[];if(a=Number(r==null?void 0:r.total)||0,n.push(...d),d.length<t||n.length>=a)break}return{trades:n,total:a}}function Q(e,o){const a={or_mid:"Mitad del OR",or_retracement:"Retroceso del OR",breakout_level:"Nivel de ruptura",half_leg:"Mitad de la pierna",none:"Entrada directa"}[e];return a?k(o,a):e}function W(e,o){const a={close:"Cierre de vela",touch:"Toque del nivel"}[e];return a?k(o,a):e}function U(e,o){const a={structural:"Estructural",or_mid:"Mitad del OR",atr:"ATR",confirmation:"Confirmación"}[e];return a?k(o,a):e}function V(e,o){var N;const n=(g,M)=>k(o,g,M),a=(e==null?void 0:e.settings)??{},s=a.strategy??{},t=a.risk??{},r=a.orb??{},d=a.execution??{},x=a.smt??{},l=e==null?void 0:e.session,f=e==null?void 0:e.data,$=[],c=(g,M)=>$.push({label:g,value:M});c(n("Instrumento"),String((e==null?void 0:e.instrument)||a.instrument||"MNQ"));const p=(e==null?void 0:e.reference_symbol)||a.reference_symbol,S=(e==null?void 0:e.comparison_symbol)||a.comparison_symbol;(p||S)&&c(n("Referencia / SMT"),`${p||"—"} / ${S||"—"}`),c(n("Modo"),(e==null?void 0:e.mode)==="live"?n("Live trading"):n("Paper trading"));const b=f!=null&&f.label?k(o,String(f.label)):f==null?void 0:f.kind;b&&c(n("Datos"),String(b));const z=t.initial_capital??((N=e==null?void 0:e.risk)==null?void 0:N.initial_capital);if(z!=null&&c(n("Capital inicial"),F(Number(z))),t.risk_per_trade_pct!==void 0&&c(n("Riesgo por operación"),D(Number(t.risk_per_trade_pct),1)),t.max_daily_loss_pct!==void 0&&c(n("Pérdida diaria máxima"),D(Number(t.max_daily_loss_pct),1)),t.max_trades_per_day!==void 0&&c(n("Máx. operaciones/día"),String(t.max_trades_per_day)),t.max_contracts!==void 0&&c(n("Máx. contratos"),String(t.max_contracts)),t.max_sl_ticks!==void 0&&c(n("Stop máximo"),n("{ticks} ticks",{ticks:t.max_sl_ticks})),s.tp_rr!==void 0&&c("Take Profit",`${y(Number(s.tp_rr),1)} R`),s.entry_reference&&c(n("Referencia de entrada"),Q(String(s.entry_reference),o)),s.entry_trigger&&c(n("Disparador"),W(String(s.entry_trigger),o)),s.sl_mode&&c("Stop Loss",U(String(s.sl_mode),o)),s.confirm_tf&&c(n("Confirmación"),String(s.confirm_tf)),s.use_smt!==void 0||x.enabled!==void 0){const g=s.use_smt!==!1&&x.enabled!==!1;c("SMT",n(g?"Sí":"No"))}const _=r.start||(l==null?void 0:l.or_start),R=r.end||(l==null?void 0:l.or_end);(_||R)&&c("Opening Range",`${_||"—"}–${R||"—"} ET`);const h=t.trade_window_start||(l==null?void 0:l.trade_window_start),q=t.trade_window_end||(l==null?void 0:l.trade_window_end);(h||q)&&c(n("Ventana de trading"),`${h||"—"}–${q||"—"} ET`);const T=t.session_close_time||(l==null?void 0:l.close_time);if(T&&c(n("Cierre de sesión"),`${T} ET`),d.commission_per_contract_side!==void 0&&c(n("Comisión"),n("{value} por contrato y lado",{value:F(Number(d.commission_per_contract_side))})),d.slippage_ticks!==void 0){const g=Number(d.slippage_ticks);c("Slippage",n(g===1?"{ticks} tick":"{ticks} ticks",{ticks:g}))}const w=r.timezone||(l==null?void 0:l.timezone);return w&&c(n("Zona horaria"),String(w)),$}function X(e,o){const n=(u,v)=>k(o,u,v);if(e.length<2)return`<p class="empty">${i(n("Sin curva de equity todavía. Se dibuja cuando hay operaciones cerradas."))}</p>`;const a=760,s=230,t=68,r=14,d=14,x=28,l=a-t-r,f=s-d-x,$=e.map(u=>u.equity),c=Math.min(...$),p=Math.max(...$),S=p-c||Math.abs(p)||1,b=u=>t+u/(e.length-1)*l,z=u=>d+(1-(u-c)/S)*f,_=e.map((u,v)=>[b(v),z(u.equity)]),R=_.map(([u,v],A)=>`${A===0?"M":"L"}${u.toFixed(1)},${v.toFixed(1)}`).join(" "),h=(d+f).toFixed(1),q=`${R} L${b(e.length-1).toFixed(1)},${h} L${t},${h} Z`,T=e[e.length-1].equity>=e[0].equity,w=T?"#0f8a5f":"#c53030",N=T?"rgba(15, 138, 95, 0.12)":"rgba(197, 48, 48, 0.10)",g=[0,.5,1].map(u=>{const v=d+u*f,A=p-u*S;return`<line x1="${t}" y1="${v.toFixed(1)}" x2="${a-r}" y2="${v.toFixed(1)}" stroke="#e2e8f0" stroke-width="1"/><text x="${t-8}" y="${(v+3).toFixed(1)}" text-anchor="end" class="axis">${i(F(A,0))}</text>`}).join(""),M=P(e[0].ts).slice(0,10),C=P(e[e.length-1].ts).slice(0,10),j=_[_.length-1],m=F(e[0].equity),L=F(e[e.length-1].equity);return`<svg viewBox="0 0 ${a} ${s}" width="100%" role="img" aria-label="${i(n("Curva de equity de {count} puntos",{count:e.length}))}">`+g+`<path d="${q}" fill="${N}"/><path d="${R}" fill="none" stroke="${w}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/><circle cx="${j[0].toFixed(1)}" cy="${j[1].toFixed(1)}" r="3.5" fill="${w}"/><text x="${t}" y="${s-8}" class="axis">${i(M)}</text><text x="${a-r}" y="${s-8}" text-anchor="end" class="axis">${i(C)}</text></svg><div class="chart-foot"><span>${i(n("Inicio: {value}",{value:m}))}</span><span>${i(n("Final: {value}",{value:L}))}</span></div>`}function J(e,o,n){const a=(r,d)=>k(n,r,d);if(!e.length)return`<p class="empty">${i(a("Sin operaciones en este periodo."))}</p>`;const s=e.map(r=>{const d=r.direction==="long"?a("Larga"):a("Corta"),x=r.pnl>0?"pos":r.pnl<0?"neg":"",l=r.r_multiple>0?"pos":r.r_multiple<0?"neg":"",[f,$]=P(r.exit_ts).replace(" ET","").split(" ");return`<tr><td class="mono"><div>${i(f)}</div><div class="time">${i($)}</div></td><td>${i(r.symbol)}</td><td>${i(d)}</td><td class="num">${i(r.qty)}</td><td class="num mono">${i(y(r.entry_price))}</td><td class="num mono">${i(y(r.exit_price))}</td><td class="num mono ${x}">${i(E(r.pnl))}</td><td class="num mono ${l}">${i(y(r.r_multiple))}</td><td class="num mono">${i(G(r.duration_sec))}</td><td>${i(r.signal_type)}</td><td>${i(H(r.exit_reason,n))}</td></tr>`}).join(""),t=o>e.length?`<p class="note">${i(a("Se muestran las {shown} operaciones más recientes de {total}.",{shown:e.length,total:o}))}</p>`:"";return`<div class="table-wrap"><table><thead><tr><th>${i(a("Salida (ET)"))}</th><th>${i(a("Instrumento"))}</th><th>${i(a("Dirección"))}</th><th class="num">${i(a("Cant."))}</th><th class="num">${i(a("Entrada"))}</th><th class="num">${i(a("Salida"))}</th><th class="num">${i(a("Resultado"))}</th><th class="num">R</th><th class="num">${i(a("Duración"))}</th><th>${i(a("Señal"))}</th><th>${i(a("Motivo de salida"))}</th></tr></thead><tbody>${s}</tbody></table></div>${t}`}const K=`
>>>>>>>> 43eb369 (Mejora accesibilidad WCAG 2.2 AA en la interfaz):frontend/dist/assets/report-B9Q4UzyC.js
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
`.trim();function ne(e){const{stats:o,snapshot:n,periodLabel:a}=e,s=e.lang??"es",t=(m,L)=>k(s,m,L),r=e.generatedAt??Math.floor(Date.now()/1e3),d=[...e.trades||[]].sort((m,L)=>m.exit_ts-L.exit_ts),x=e.totalTrades??d.length,l=(e.filters||[]).filter(Boolean),f=(n==null?void 0:n.settings)??{},$=(n==null?void 0:n.instrument)||f.instrument||"MNQ",c=(n==null?void 0:n.mode)==="live"?t("Live trading"):t("Paper trading"),p=n==null?void 0:n.data,S=!!(p!=null&&p.simulated||(p==null?void 0:p.quality)==="simulated"||(p==null?void 0:p.kind)==="simulated"||(p==null?void 0:p.kind)==="synthetic"),b=Z(d,o,x),z=b.from!==null&&b.to!==null?`${F(b.from).slice(0,10)} → ${F(b.to).slice(0,10)} (ET)`:t("Sin operaciones"),_=F(r),R=o.trades===0?"—":o.profit_factor===null?"∞":y(o.profit_factor),h=m=>m>0?"pos":m<0?"neg":"",T=[{label:t("Operaciones"),value:String(o.trades),sub:t("{wins}G · {losses}P · {breakeven}BE",{wins:o.wins,losses:o.losses,breakeven:o.breakeven})},{label:"Win rate",value:D(o.win_rate,1),sub:t("{wins}G / {losses}P",{wins:o.wins,losses:o.losses})},{label:"Profit factor",value:R,sub:t("Bruto ganado / perdido")},{label:t("Expectativa"),value:E(o.expectancy),sub:t("Por operación"),tone:h(o.expectancy)},{label:t("Beneficio neto"),value:E(o.net_profit),sub:t("Comisiones {fees}",{fees:P(o.fees)}),tone:h(o.net_profit)},{label:t("Drawdown máx."),value:D(o.max_drawdown_pct,2),sub:P(-o.max_drawdown),tone:o.max_drawdown>0?"neg":""},{label:"Sharpe / Sortino",value:`${o.sharpe===null?"—":y(o.sharpe)} / ${o.sortino===null?"—":y(o.sortino)}`,sub:t("Anualizado (252)")},{label:t("Promedio R"),value:y(o.avg_r),sub:t("Total {total} R",{total:y(o.total_r)}),tone:h(o.avg_r)},{label:t("Ganancia media"),value:E(o.avg_win),sub:t("Mejor {value}",{value:E(o.best_trade)}),tone:o.avg_win>0?"pos":""},{label:t("Pérdida media"),value:E(o.avg_loss),sub:t("Peor {value}",{value:E(o.worst_trade)}),tone:o.avg_loss<0?"neg":""},{label:t("Racha"),value:t("{best}G / {worst}P",{best:o.best_win_streak,worst:o.worst_loss_streak}),sub:t("Mejor ganadora / peor perdedora")},{label:t("Duración media"),value:`${Math.round((o.avg_duration_sec||0)/60)} min`,sub:t("Por operación")}].map(m=>`<div class="metric"><span class="label">${i(m.label)}</span><span class="value ${m.tone||""}">${i(m.value)}</span>`+(m.sub?`<span class="sub">${i(m.sub)}</span>`:"")+"</div>").join(""),w=V(n,s),N=w.length?`<div class="config-grid">${w.map(m=>`<div class="config-item"><span>${i(m.label)}</span><strong>${i(m.value)}</strong></div>`).join("")}</div>`:`<p class="empty">${i(t("Sin datos de configuración."))}</p>`,g=[`<div><dt>${i(t("Rango de fechas"))}</dt><dd>${i(z)}</dd></div>`,`<div><dt>${i(t("Generado"))}</dt><dd>${i(_)}</dd></div>`,...l.length?[`<div><dt>${i(t("Filtros"))}</dt><dd>${i(l.join(" · "))}</dd></div>`]:[]].join(""),M=l.length?`<p class="note">${i(t("Lista filtrada: {filters}. Las métricas de arriba corresponden al periodo seleccionado.",{filters:l.join(" · ")}))}</p>`:"",C=o.trades===0?`<p class="note">${i(t("No hay operaciones en este periodo. Las métricas están a cero."))}</p>`:"",j=S?`<div class="warn"><strong>${i(t("Datos simulados."))}</strong> ${i(t("Este informe usa el replay simulado del bot y no representa el mercado real."))}</div>`:"";return`<!doctype html>
<html lang="${s}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${i(t("Informe de rendimiento · YEDTradingBot"))}</title>
<style>${K}</style>
</head>
<body>
<main class="report">
<header class="head">
  <div>
    <p class="kicker">YEDTradingBot</p>
    <h1>${i(t("Informe de rendimiento"))}</h1>
    <p class="sub">${i($)} · ${i(c)} · ${i(t("Periodo: {period}",{period:a}))}</p>
  </div>
  <dl class="meta">${g}</dl>
</header>
${j}
<section>
  <h2>${i(t("Resumen"))}</h2>
  <div class="metrics">${T}</div>
  ${C}
</section>
<section>
  <h2>${i(t("Curva de equity"))}</h2>
  <div class="chart">${X(o.equity_curve||[],s)}</div>
</section>
<section>
  <h2>${i(t("Configuración"))}</h2>
  ${N}
</section>
<section>
  <h2>${i(t("Operaciones"))} <span class="count">${d.length}</span></h2>
  ${M}
  ${J(d,x,s)}
</section>
<footer>
  <p>${i(t("Generado por YEDTradingBot el {date}.",{date:_}))}</p>
  <p>${i(t("Los resultados pasados no garantizan resultados futuros. Este informe no es asesoría financiera."))}</p>
</footer>
</main>
</body>
</html>
`}export{ne as b,oe as l,te as r};
