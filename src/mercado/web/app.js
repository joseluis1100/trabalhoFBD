const estado = {
  pagCat: 1,
  pagProd: 1,
  pagForn: 1,
  pagFunc: 1,
  itensVenda: [],
};

function mostrarAlerta(msg, tipo = "ok") {
  const el = document.getElementById("alerta");
  el.className = `alerta ${tipo}`;
  el.innerHTML = `<span>${escaparHtml(msg)}</span><button class="btn-secondary btn-sm" onclick="this.parentElement.classList.add('oculto')">Fechar</button>`;
}

function escaparHtml(v) {
  return String(v ?? "").replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));
}

async function api(url, opts = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
    ...opts,
  });
  if (res.status === 204) return null;
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    const msgs = body?.erros?.join(" | ") || `Erro HTTP ${res.status}`;
    mostrarAlerta(`(${res.status}) ${msgs}`, "erro");
    throw new Error(msgs);
  }
  return body;
}

function parseRef(valor, campoNatural) {
  const limpo = valor.trim();
  return /^\d{1,9}$/.test(limpo) ? { id: Number(limpo) } : { [campoNatural]: limpo };
}

function formatarCelula(col, val) {
  if (val === null || val === undefined) return "";
  const s = String(val);
  if (col.startsWith("status_")) {
    const cls = s.includes("SEM") || s.includes("CRÍTICO") || s.includes("VENCIDO")
      ? "danger"
      : s.includes("ALERTA") || s.includes("LIMITE") ? "warn" : "ok";
    return `<span class="badge ${cls}">${escaparHtml(s)}</span>`;
  }
  return escaparHtml(s);
}

function renderTabela(containerId, linhas, acoesFn = null) {
  const el = document.getElementById(containerId);
  if (!linhas || linhas.length === 0) {
    el.innerHTML = `<p style="color: var(--muted)">Nenhum registro encontrado.</p>`;
    return;
  }
  const cols = Object.keys(linhas[0]);
  const ths = cols.map((c) => `<th>${escaparHtml(c)}</th>`).join("") + (acoesFn ? "<th>Ações</th>" : "");
  const trs = linhas.map((row) => {
    const tds = cols.map((c) => `<td>${formatarCelula(c, row[c])}</td>`).join("");
    return `<tr>${tds}${acoesFn ? `<td>${acoesFn(row)}</td>` : ""}</tr>`;
  }).join("");
  el.innerHTML = `<table><thead><tr>${ths}</tr></thead><tbody>${trs}</tbody></table>`;
}

function renderPaginacao(containerId, pagina, qtdRetornada, limite, onMudar) {
  const el = document.getElementById(containerId);
  el.innerHTML = `
    <button class="btn-secondary btn-sm" ${pagina <= 1 ? "disabled" : ""} id="${containerId}-prev">Anterior</button>
    <span>Página ${pagina}</span>
    <button class="btn-secondary btn-sm" ${qtdRetornada < limite ? "disabled" : ""} id="${containerId}-next">Próxima</button>
  `;
  el.querySelector(`#${containerId}-prev`).onclick = () => onMudar(pagina - 1);
  el.querySelector(`#${containerId}-next`).onclick = () => onMudar(pagina + 1);
}

// ------------------------------------------------------------------ Navegação
document.getElementById("nav-tabs").addEventListener("click", (e) => {
  const btn = e.target.closest(".tab");
  if (!btn) return;
  document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
  document.querySelectorAll(".painel").forEach((p) => p.classList.remove("ativo"));
  btn.classList.add("active");
  document.getElementById(`tab-${btn.dataset.tab}`).classList.add("ativo");
  carregarAba(btn.dataset.tab);
});

function carregarAba(tab) {
  if (tab === "relatorios") { carregarKpis(); rodarRelatorio(); }
  if (tab === "movimentacoes") { carregarLotes(); carregarMovs(); }
  if (tab === "produtos") carregarProdutos();
  if (tab === "categorias") carregarCategorias();
  if (tab === "fornecedores") carregarFornecedores();
  if (tab === "funcionarios") carregarFuncionarios();
}

// ------------------------------------------------------------------ Relatórios
async function carregarKpis() {
  const [painel, baixo] = await Promise.all([
    api("/relatorios/painel-estoque"),
    api("/relatorios/estoque-baixo"),
  ]);
  const valorTotal = painel.reduce((acc, p) => acc + Number(p.valor_total_em_estoque), 0);
  const vencidos = painel.filter((p) => p.status_validade.includes("VENCIDO")).length;
  document.getElementById("kpis-resumo").innerHTML = `
    <div class="kpi"><div class="rotulo">Produtos cadastrados</div><div class="valor">${painel.length}</div></div>
    <div class="kpi"><div class="rotulo">Abaixo do mínimo</div><div class="valor" style="color:var(--danger)">${baixo.length}</div></div>
    <div class="kpi"><div class="rotulo">Com lote vencido</div><div class="valor" style="color:var(--warn)">${vencidos}</div></div>
    <div class="kpi"><div class="rotulo">Valor total em estoque</div><div class="valor">R$ ${valorTotal.toFixed(2)}</div></div>
  `;
}

function atualizarParamsRelatorio() {
  const tipo = document.getElementById("rel-tipo").value;
  const box = document.getElementById("rel-params");
  if (tipo === "painel-estoque" || tipo === "estoque-baixo") {
    box.innerHTML = `<input id="rp-cat" type="number" min="1" placeholder="Categoria ID (opcional)">`;
  } else if (tipo === "auditoria") {
    box.innerHTML = `
      <select id="rp-tipo"><option value="">Todos tipos</option><option value="ENTRADA">ENTRADA</option><option value="SAÍDA">SAÍDA</option></select>
      <input id="rp-prod" type="number" min="1" placeholder="Produto ID">
    `;
  } else if (tipo === "validade") {
    box.innerHTML = `
      <input id="rp-dias" type="number" min="0" value="45" style="width:90px">
      <label class="check"><input id="rp-venc" type="checkbox"> Incluir vencidos</label>
    `;
  } else if (tipo === "rastreabilidade") {
    box.innerHTML = `<input id="rp-prod" type="number" min="1" value="1" placeholder="Produto ID" style="width:110px">`;
  } else if (tipo === "fornecedores-categoria") {
    box.innerHTML = `<input id="rp-catnome" value="Alimentos" placeholder="Categoria">`;
  } else if (tipo === "fornecedores") {
    box.innerHTML = `<input id="rp-minent" type="number" min="0" value="0" placeholder="Mín. entregas" style="width:110px">`;
  } else if (tipo === "acima-media") {
    box.innerHTML = `<input id="rp-minest" type="number" min="1" value="1" placeholder="Estoque mín." style="width:110px">`;
  } else if (tipo === "escalas") {
    box.innerHTML = `<input id="rp-termo" value="Sábado" placeholder="Termo escala">`;
  } else {
    box.innerHTML = "";
  }
}

async function rodarRelatorio() {
  const tipo = document.getElementById("rel-tipo").value;
  let url = `/relatorios/${tipo}`;
  const qs = new URLSearchParams();
  if (tipo === "painel-estoque" || tipo === "estoque-baixo") {
    const c = document.getElementById("rp-cat")?.value;
    if (c) qs.set("categoria_id", c);
  } else if (tipo === "auditoria") {
    const t = document.getElementById("rp-tipo")?.value;
    const p = document.getElementById("rp-prod")?.value;
    if (t) qs.set("tipo", t);
    if (p) qs.set("produto_id", p);
  } else if (tipo === "validade") {
    qs.set("dias", document.getElementById("rp-dias")?.value || "45");
    qs.set("incluir_vencidos", document.getElementById("rp-venc")?.checked ? "true" : "false");
  } else if (tipo === "rastreabilidade") {
    url = `/relatorios/rastreabilidade/${document.getElementById("rp-prod")?.value || 1}`;
  } else if (tipo === "fornecedores-categoria") {
    qs.set("categoria", document.getElementById("rp-catnome")?.value || "Alimentos");
  } else if (tipo === "fornecedores") {
    qs.set("min_entregas", document.getElementById("rp-minent")?.value || "0");
  } else if (tipo === "acima-media") {
    qs.set("min_estoque", document.getElementById("rp-minest")?.value || "1");
  } else if (tipo === "escalas") {
    qs.set("termo", document.getElementById("rp-termo")?.value || "Sábado");
  }
  const query = qs.toString();
  const dados = await api(query ? `${url}?${query}` : url);
  renderTabela("rel-resultado", dados);
}

document.getElementById("rel-tipo").addEventListener("change", () => {
  atualizarParamsRelatorio();
  rodarRelatorio();
});
document.getElementById("btn-rodar-relatorio").addEventListener("click", rodarRelatorio);

// ------------------------------------------------------------------ Movimentações & Lotes
async function carregarLotes() {
  const qs = new URLSearchParams({ limite: "20", pagina: "1" });
  const p = document.getElementById("lote-filtro-prod").value;
  const d = document.getElementById("lote-filtro-dias").value;
  if (p) qs.set("produto_id", p);
  if (d) qs.set("vencendo_em", d);
  if (document.getElementById("lote-filtro-estoque").checked) qs.set("com_estoque", "true");
  renderTabela("tabela-lotes", await api(`/lotes?${qs}`));
}

async function carregarMovs() {
  const qs = new URLSearchParams({ limite: "20", pagina: "1" });
  const t = document.getElementById("mov-filtro-tipo").value;
  const p = document.getElementById("mov-filtro-prod").value;
  if (t) qs.set("tipo", t);
  if (p) qs.set("produto_id", p);
  renderTabela("tabela-movs", await api(`/movimentacoes?${qs}`));
}

document.getElementById("btn-filtrar-lotes").onclick = carregarLotes;
document.getElementById("btn-filtrar-movs").onclick = carregarMovs;

document.getElementById("form-entrada").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = e.target;
  const payload = {
    funcionario: parseRef(f.func.value, "cpf"),
    fornecedor: parseRef(f.forn.value, "cnpj"),
    produto_id: Number(f.produto_id.value),
    num_lote: Number(f.num_lote.value),
    nota_fiscal: Number(f.nota_fiscal.value),
    qtd: Number(f.qtd.value),
    data_validade: f.data_validade.value || null,
  };
  const res = await api("/movimentacoes/entradas", { method: "POST", body: JSON.stringify(payload) });
  mostrarAlerta(`Entrada #${res.id} registrada! Estoque atual do lote: ${res.estoque_lote_atual}`);
  f.reset();
  carregarLotes();
  carregarMovs();
});

document.getElementById("form-saida").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = e.target;
  const payload = {
    funcionario: parseRef(f.func.value, "cpf"),
    produto_id: Number(f.produto_id.value),
    num_lote: Number(f.num_lote.value),
    qtd: Number(f.qtd.value),
    motivo_baixa: f.motivo_baixa.value,
  };
  const res = await api("/movimentacoes/saidas", { method: "POST", body: JSON.stringify(payload) });
  mostrarAlerta(`Saída #${res.id} registrada! Estoque atual do lote: ${res.estoque_lote_atual}`);
  f.reset();
  carregarLotes();
  carregarMovs();
});

function renderItensVenda() {
  const ul = document.getElementById("venda-itens");
  ul.innerHTML = estado.itensVenda.map((it, idx) => `
    <li>
      <span>Produto ${it.produto_id} | Lote ${it.num_lote} | Qtd ${it.qtd}</span>
      <button type="button" class="btn-danger btn-sm" onclick="removerItemVenda(${idx})">x</button>
    </li>
  `).join("");
}
window.removerItemVenda = (idx) => { estado.itensVenda.splice(idx, 1); renderItensVenda(); };

document.getElementById("btn-add-item").onclick = () => {
  const p = Number(document.getElementById("item-prod").value);
  const l = Number(document.getElementById("item-lote").value);
  const q = Number(document.getElementById("item-qtd").value);
  if (!p || !l || !q) { mostrarAlerta("Informe produto, lote e quantidade do item", "erro"); return; }
  estado.itensVenda.push({ produto_id: p, num_lote: l, qtd: q });
  document.getElementById("item-prod").value = "";
  document.getElementById("item-lote").value = "";
  document.getElementById("item-qtd").value = "";
  renderItensVenda();
};

document.getElementById("form-venda").addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    funcionario: parseRef(document.getElementById("venda-func").value, "cpf"),
    itens: estado.itensVenda,
    motivo_baixa: document.getElementById("venda-motivo").value,
  };
  const res = await api("/movimentacoes/vendas", { method: "POST", body: JSON.stringify(payload) });
  mostrarAlerta(`Venda registrada: ${res.total_itens} item(ns), ${res.total_unidades} unidade(s)!`);
  estado.itensVenda = [];
  renderItensVenda();
  carregarLotes();
  carregarMovs();
});

// ------------------------------------------------------------------ Produtos
async function carregarProdutos() {
  const qs = new URLSearchParams({ limite: "10", pagina: String(estado.pagProd) });
  const nome = document.getElementById("prod-filtro-nome").value.trim();
  const cat = document.getElementById("prod-filtro-cat").value;
  if (nome) qs.set("nome", nome);
  if (cat) qs.set("categoria_id", cat);
  if (document.getElementById("prod-filtro-baixo").checked) qs.set("abaixo_minimo", "true");
  const lista = await api(`/produtos?${qs}`);
  renderTabela("tabela-produtos", lista, (r) => `
    <button class="btn-secondary btn-sm" onclick='editarProduto(${JSON.stringify(r)})'>Editar</button>
    <button class="btn-danger btn-sm" onclick="removerProduto(${r.id})">Excluir</button>
  `);
  renderPaginacao("pag-produtos", estado.pagProd, lista.length, 10, (p) => { estado.pagProd = p; carregarProdutos(); });
}

window.editarProduto = (r) => {
  const f = document.getElementById("form-produto");
  f.id.value = r.id;
  f.nome.value = r.nome;
  f.categoria_id.value = r.categoria_id;
  f.preco.value = r.preco;
  f.estoque_minimo.value = r.estoque_minimo;
  document.getElementById("prod-form-titulo").textContent = `Editar Produto #${r.id}`;
  document.getElementById("btn-prod-cancelar").classList.remove("oculto");
};
window.removerProduto = async (id) => {
  await api(`/produtos/${id}`, { method: "DELETE" });
  mostrarAlerta(`Produto ${id} removido.`);
  carregarProdutos();
};
document.getElementById("btn-prod-cancelar").onclick = () => {
  document.getElementById("form-produto").reset();
  document.getElementById("form-produto").id.value = "";
  document.getElementById("prod-form-titulo").textContent = "Novo Produto";
  document.getElementById("btn-prod-cancelar").classList.add("oculto");
};
document.getElementById("btn-filtrar-prod").onclick = () => { estado.pagProd = 1; carregarProdutos(); };
document.getElementById("form-produto").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = e.target;
  const payload = {
    nome: f.nome.value,
    categoria_id: Number(f.categoria_id.value),
    preco: f.preco.value,
    estoque_minimo: Number(f.estoque_minimo.value),
  };
  if (f.id.value) {
    await api(`/produtos/${f.id.value}`, { method: "PATCH", body: JSON.stringify(payload) });
    mostrarAlerta(`Produto #${f.id.value} atualizado.`);
  } else {
    const c = await api("/produtos", { method: "POST", body: JSON.stringify(payload) });
    mostrarAlerta(`Produto #${c.id} criado.`);
  }
  document.getElementById("btn-prod-cancelar").click();
  carregarProdutos();
});

// ------------------------------------------------------------------ Categorias
async function carregarCategorias() {
  const qs = new URLSearchParams({ limite: "10", pagina: String(estado.pagCat) });
  const nome = document.getElementById("cat-filtro-nome").value.trim();
  if (nome) qs.set("nome", nome);
  const lista = await api(`/categorias?${qs}`);
  renderTabela("tabela-categorias", lista, (r) => `
    <button class="btn-secondary btn-sm" onclick='editarCategoria(${JSON.stringify(r)})'>Editar</button>
    <button class="btn-danger btn-sm" onclick="removerCategoria(${r.id})">Excluir</button>
  `);
  renderPaginacao("pag-categorias", estado.pagCat, lista.length, 10, (p) => { estado.pagCat = p; carregarCategorias(); });
}

window.editarCategoria = (r) => {
  const f = document.getElementById("form-categoria");
  f.id.value = r.id;
  f.nome.value = r.nome;
  document.getElementById("cat-form-titulo").textContent = `Editar Categoria #${r.id}`;
  document.getElementById("btn-cat-cancelar").classList.remove("oculto");
};
window.removerCategoria = async (id) => {
  await api(`/categorias/${id}`, { method: "DELETE" });
  mostrarAlerta(`Categoria ${id} removida.`);
  carregarCategorias();
};
document.getElementById("btn-cat-cancelar").onclick = () => {
  document.getElementById("form-categoria").reset();
  document.getElementById("form-categoria").id.value = "";
  document.getElementById("cat-form-titulo").textContent = "Nova Categoria";
  document.getElementById("btn-cat-cancelar").classList.add("oculto");
};
document.getElementById("btn-filtrar-cat").onclick = () => { estado.pagCat = 1; carregarCategorias(); };
document.getElementById("form-categoria").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = e.target;
  if (f.id.value) {
    await api(`/categorias/${f.id.value}`, { method: "PATCH", body: JSON.stringify({ nome: f.nome.value }) });
    mostrarAlerta(`Categoria #${f.id.value} atualizada.`);
  } else {
    const c = await api("/categorias", { method: "POST", body: JSON.stringify({ nome: f.nome.value }) });
    mostrarAlerta(`Categoria #${c.id} criada.`);
  }
  document.getElementById("btn-cat-cancelar").click();
  carregarCategorias();
});

// ------------------------------------------------------------------ Fornecedores
async function carregarFornecedores() {
  const qs = new URLSearchParams({ limite: "10", pagina: String(estado.pagForn) });
  const r = document.getElementById("forn-filtro-razao").value.trim();
  if (r) qs.set("razao_social", r);
  const lista = await api(`/fornecedores?${qs}`);
  renderTabela("tabela-fornecedores", lista, (row) => `
    <button class="btn-secondary btn-sm" onclick='gerirTelefones("fornecedor", ${row.id}, ${JSON.stringify(row.razao_social)})'>Telefones</button>
    <button class="btn-secondary btn-sm" onclick='editarFornecedor(${JSON.stringify(row)})'>Editar</button>
    <button class="btn-danger btn-sm" onclick="removerFornecedor(${row.id})">Excluir</button>
  `);
  renderPaginacao("pag-fornecedores", estado.pagForn, lista.length, 10, (p) => { estado.pagForn = p; carregarFornecedores(); });
}

window.editarFornecedor = (r) => {
  const f = document.getElementById("form-fornecedor");
  f.id.value = r.id;
  f.razao_social.value = r.razao_social;
  f.cnpj.required = false;
  document.getElementById("forn-cnpj-wrap").classList.add("oculto");
  document.getElementById("forn-tel-wrap").classList.add("oculto");
  document.getElementById("forn-form-titulo").textContent = `Editar Fornecedor #${r.id}`;
  document.getElementById("btn-forn-cancelar").classList.remove("oculto");
};
window.removerFornecedor = async (id) => {
  await api(`/fornecedores/${id}`, { method: "DELETE" });
  mostrarAlerta(`Fornecedor #${id} removido.`);
  document.getElementById("forn-telefones-box").classList.add("oculto");
  carregarFornecedores();
};
document.getElementById("btn-forn-cancelar").onclick = () => {
  const f = document.getElementById("form-fornecedor");
  f.reset();
  f.id.value = "";
  f.cnpj.required = true;
  document.getElementById("forn-cnpj-wrap").classList.remove("oculto");
  document.getElementById("forn-tel-wrap").classList.remove("oculto");
  document.getElementById("forn-form-titulo").textContent = "Novo Fornecedor";
  document.getElementById("btn-forn-cancelar").classList.add("oculto");
};
document.getElementById("btn-filtrar-forn").onclick = () => { estado.pagForn = 1; carregarFornecedores(); };
document.getElementById("form-fornecedor").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = e.target;
  if (f.id.value) {
    await api(`/fornecedores/${f.id.value}`, { method: "PATCH", body: JSON.stringify({ razao_social: f.razao_social.value }) });
    mostrarAlerta(`Fornecedor #${f.id.value} atualizado.`);
  } else {
    const tels = f.telefones.value.split(",").map((s) => s.trim()).filter(Boolean);
    const c = await api("/fornecedores", {
      method: "POST",
      body: JSON.stringify({ cnpj: f.cnpj.value, razao_social: f.razao_social.value, telefones: tels }),
    });
    mostrarAlerta(`Fornecedor #${c.id} criado.`);
  }
  document.getElementById("btn-forn-cancelar").click();
  carregarFornecedores();
});

// ------------------------------------------------------------------ Funcionários
async function carregarFuncionarios() {
  const qs = new URLSearchParams({ limite: "10", pagina: String(estado.pagFunc) });
  const nome = document.getElementById("func-filtro-nome").value.trim();
  const escala = document.getElementById("func-filtro-escala").value.trim();
  if (nome) qs.set("nome", nome);
  if (escala) qs.set("escala", escala);
  const lista = await api(`/funcionarios?${qs}`);
  renderTabela("tabela-funcionarios", lista, (row) => `
    <button class="btn-secondary btn-sm" onclick='gerirTelefones("funcionario", ${row.id}, ${JSON.stringify(row.nome)})'>Telefones</button>
    <button class="btn-secondary btn-sm" onclick='editarFuncionario(${JSON.stringify(row)})'>Editar</button>
    <button class="btn-danger btn-sm" onclick="removerFuncionario(${row.id})">Excluir</button>
  `);
  renderPaginacao("pag-funcionarios", estado.pagFunc, lista.length, 10, (p) => { estado.pagFunc = p; carregarFuncionarios(); });
}

window.editarFuncionario = (r) => {
  const f = document.getElementById("form-funcionario");
  f.id.value = r.id;
  f.nome.value = r.nome;
  f.cargo.value = r.cargo;
  f.escala.value = r.escala;
  f.gerente.value = r.gerente_id || "";
  f.sem_gerente.checked = false;
  f.cpf.required = false;
  document.getElementById("func-cpf-wrap").classList.add("oculto");
  document.getElementById("func-tel-wrap").classList.add("oculto");
  document.getElementById("func-sem-gerente-wrap").classList.remove("oculto");
  document.getElementById("func-form-titulo").textContent = `Editar Funcionário #${r.id}`;
  document.getElementById("btn-func-cancelar").classList.remove("oculto");
};
window.removerFuncionario = async (id) => {
  await api(`/funcionarios/${id}`, { method: "DELETE" });
  mostrarAlerta(`Funcionário #${id} removido.`);
  document.getElementById("func-telefones-box").classList.add("oculto");
  carregarFuncionarios();
};
document.getElementById("btn-func-cancelar").onclick = () => {
  const f = document.getElementById("form-funcionario");
  f.reset();
  f.id.value = "";
  f.cpf.required = true;
  document.getElementById("func-cpf-wrap").classList.remove("oculto");
  document.getElementById("func-tel-wrap").classList.remove("oculto");
  document.getElementById("func-sem-gerente-wrap").classList.add("oculto");
  document.getElementById("func-form-titulo").textContent = "Novo Funcionário";
  document.getElementById("btn-func-cancelar").classList.add("oculto");
};
document.getElementById("btn-filtrar-func").onclick = () => { estado.pagFunc = 1; carregarFuncionarios(); };
document.getElementById("form-funcionario").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = e.target;
  const ger = f.gerente.value.trim();
  if (f.id.value) {
    const payload = { nome: f.nome.value, cargo: f.cargo.value, escala: f.escala.value };
    if (f.sem_gerente.checked) payload.gerente = null;
    else if (ger) payload.gerente = parseRef(ger, "cpf");
    await api(`/funcionarios/${f.id.value}`, { method: "PATCH", body: JSON.stringify(payload) });
    mostrarAlerta(`Funcionário #${f.id.value} atualizado.`);
  } else {
    const tels = f.telefones.value.split(",").map((s) => s.trim()).filter(Boolean);
    const payload = {
      cpf: f.cpf.value,
      nome: f.nome.value,
      cargo: f.cargo.value,
      escala: f.escala.value,
      gerente: ger ? parseRef(ger, "cpf") : null,
      telefones: tels,
    };
    const c = await api("/funcionarios", { method: "POST", body: JSON.stringify(payload) });
    mostrarAlerta(`Funcionário #${c.id} criado.`);
  }
  document.getElementById("btn-func-cancelar").click();
  carregarFuncionarios();
});

// ------------------------------------------------------------------ Telefones compartilhado
window.gerirTelefones = async (tipo, id, nome) => {
  const base = tipo === "fornecedor" ? `/fornecedores/${id}/telefones` : `/funcionarios/${id}/telefones`;
  const box = document.getElementById(tipo === "fornecedor" ? "forn-telefones-box" : "func-telefones-box");
  const tels = await api(base);
  box.classList.remove("oculto");
  box.innerHTML = `
    <div class="card-header">
      <strong>Telefones de ${escaparHtml(nome)} (#${id})</strong>
      <div class="inline-controls">
        <input id="novo-tel-${tipo}" placeholder="Novo número">
        <button class="btn-primary btn-sm" id="add-tel-${tipo}">Adicionar</button>
      </div>
    </div>
    <ul class="lista-itens">
      ${tels.map((n) => `
        <li><span>${escaparHtml(n)}</span>
        <button class="btn-danger btn-sm" onclick="apagarTelefone('${tipo}', ${id}, '${escaparHtml(nome)}', '${escaparHtml(n)}')">Remover</button></li>
      `).join("") || "<li style='color:var(--muted)'>Sem telefones cadastrados.</li>"}
    </ul>
  `;
  document.getElementById(`add-tel-${tipo}`).onclick = async () => {
    const num = document.getElementById(`novo-tel-${tipo}`).value;
    await api(base, { method: "POST", body: JSON.stringify({ numero: num }) });
    mostrarAlerta("Telefone adicionado.");
    gerirTelefones(tipo, id, nome);
  };
};
window.apagarTelefone = async (tipo, id, nome, numero) => {
  const base = tipo === "fornecedor" ? `/fornecedores/${id}/telefones` : `/funcionarios/${id}/telefones`;
  await api(`${base}/${encodeURIComponent(numero)}`, { method: "DELETE" });
  mostrarAlerta("Telefone removido.");
  gerirTelefones(tipo, id, nome);
};

// Inicialização
atualizarParamsRelatorio();
carregarAba("relatorios");
