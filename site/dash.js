// Motor mínimo do painel: carrega os dados gerados pelo GitHub, roda os cálculos
// (calc.js) e redesenha a tela (draw.js, mes.js) sempre que um filtro muda.
(() => {
  const loaders = new Map(), calcs = [], draws = new Map(), ouvintes = [];
  const fontes = new Map(); // id -> {status, data, message, meta}
  let cache = new Map();
  let params = {};

  try {
    const q = new URLSearchParams(location.search);
    for (const k of ['evento', 'mes']) if (q.get(k)) params[k] = q.get(k);
  } catch (e) { /* sem filtros na URL */ }

  function salvaURL() {
    try {
      const q = new URLSearchParams();
      for (const [k, v] of Object.entries(params)) if (v) q.set(k, v);
      const s = q.toString();
      history.replaceState(null, '', location.pathname + (s ? '?' + s : '') + location.hash);
    } catch (e) { /* ignora */ }
  }

  function calcula(id) {
    if (cache.has(id)) return cache.get(id);
    if (fontes.has(id)) return fontes.get(id);
    const c = calcs.find((x) => x.id === id);
    if (!c) return {status: 'missing', data: [], message: 'Fonte desconhecida: ' + id};
    const ins = c.inputs.map(calcula);
    const ruim = ins.find((d) => d.status !== 'ok');
    let res;
    if (ruim) res = {status: ruim.status, data: null, message: ruim.message};
    else {
      try { res = {status: 'ok', data: c.fn(...ins.map((d) => d.data))}; }
      catch (e) { console.error(e); res = {status: 'error', data: null, message: String(e && e.message || e)}; }
    }
    cache.set(id, res);
    return res;
  }

  let agendado = false;
  function redesenha() {
    if (agendado) return;
    agendado = true;
    requestAnimationFrame(() => {
      agendado = false;
      cache = new Map();
      for (const [nome, fn] of draws) {
        document.querySelectorAll('[data-draw="' + nome + '"]').forEach((el) => {
          try { fn(el); } catch (e) { console.error('Desenho ' + nome, e); }
        });
      }
      for (const fn of ouvintes) { try { fn(); } catch (e) { console.error(e); } }
    });
  }

  window.dash = {
    loader(id, o) { loaders.set(id, o); },
    calc(id, o) { calcs.push({id, inputs: o.inputs || [], fn: o.fn}); },
    draw(nome, fn) { draws.set(nome, fn); redesenha(); },
    data(id) { return calcula(id); },
    onData(fn) { ouvintes.push(fn); try { fn(); } catch (e) { console.error(e); } },
    params() { return Object.assign({}, params); },
    setParams(o) {
      for (const [k, v] of Object.entries(o)) { if (v == null || v === '') delete params[k]; else params[k] = v; }
      salvaURL(); redesenha();
    },
    resetParams() { params = {}; salvaURL(); redesenha(); },
    refresh() { carrega(); },
    colors: ['#12936F', '#D7385E', '#3B4170', '#E4007C', '#00A6C0', '#E39B17'],
  };

  async function carrega() {
    fontes.set('lancamentos', {status: 'loading', data: []});
    redesenha();
    try {
      const r = await fetch('data/lancamentos.json', {cache: 'no-store'});
      if (!r.ok) throw new Error('HTTP ' + r.status);
      const answer = await r.json();
      const out = loaders.get('lancamentos').fn({answer, items: []});
      fontes.set('lancamentos', {status: 'ok', data: out.rows, meta: out.meta});
      mostraAtualizacao(out.meta && out.meta.gerado_em);
    } catch (e) {
      console.error(e);
      fontes.set('lancamentos', {status: 'error', data: [], message: String(e.message || e)});
      mostraAtualizacao(null);
    }
    redesenha();
  }

  function mostraAtualizacao(iso) {
    document.querySelectorAll('[data-atualizado]').forEach((el) => {
      if (!iso) { el.textContent = 'Não foi possível carregar os dados da planilha.'; el.classList.add('erro'); return; }
      const d = new Date(iso);
      const f = (o) => d.toLocaleString('pt-BR', Object.assign({timeZone: 'America/Sao_Paulo'}, o));
      el.textContent = 'Dados atualizados em ' + f({day: '2-digit', month: '2-digit', year: 'numeric'}) + ' às ' + f({hour: '2-digit', minute: '2-digit'});
      el.classList.remove('erro');
    });
  }

  let larg = window.innerWidth;
  window.addEventListener('resize', () => { if (window.innerWidth !== larg) { larg = window.innerWidth; redesenha(); } });
  document.addEventListener('DOMContentLoaded', carrega);
})();
