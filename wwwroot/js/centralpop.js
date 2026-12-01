/* centralpop.js — Central de POPs, ligada ao backend (/api/pops, /api/departments, vínculos e checklist).
   Admin: cria, edita e arquiva POPs; cria, edita e desativa departamentos.
   Colaborador: vê os próprios departamentos e os POPs publicados deles, baixa o arquivo,
   inicia um checklist ou manda feedback sobre um POP. Depende de api.js e de window.usuario (header.js). */
"use strict";

const CATEGORIAS = ["POP", "Protocolo", "Manual", "Formulário", "Outro documento"];

const $ = id => document.getElementById(id);
const grade = $("grade-setores");
const tituloSetor = $("titulo-setor");
const filtrosDocumento = $("filtros-documento");
const listaDocumentos = $("lista-documentos");
const mensagemVazia = $("mensagem-vazia");
const avisoPop = $("aviso-pop");
const pesquisaDocumento = $("pesquisa-documento");

const modalDocumento = $("modal-documento");
const formDocumento = $("form-documento");
const nomeDocumento = $("nome-documento");
const departamentoDocumento = $("departamento-documento");
const arquivoDocumento = $("arquivo-documento");
const observacaoDocumento = $("observacao-documento");
const itensChecklist = $("itens-checklist");
const vinculosLista = $("vinculos-lista");
const vinculosBusca = $("vinculos-busca");
const modalDepartamento = $("modal-departamento");
const formDepartamento = $("form-departamento");

let admin = false;
let departamentos = [];   // { id, nome, icone, codigo }
let documentos = [];      // POPs da API, já traduzidos (ver traduzir)
let links = [];           // Central de Links
let contatos = [];        // Lista telefônica
let setorAtual = null;    // id do departamento
let filtroAtual = "";     // "" = todos, "arquivados"
let departamentoParaExcluir = null;
let popPedido = Number(new URLSearchParams(location.search).get("pop")) || null; // ?pop=ID (vindo do Hub)
const detalhes = {};      // id do POP -> { links, contatos, itens } (carregado ao abrir)

/* ---------- Dados ---------- */
function avisar(mensagem) {
    avisoPop.textContent = mensagem;
    setTimeout(() => { avisoPop.textContent = ""; }, 5000);
}

function dataCurta(utc) {
    return utc ? new Date(utc).toLocaleDateString("pt-BR", { timeZone: "America/Sao_Paulo" }) : "";
}

function traduzir(p) {
    return {
        id: p.id, nome: p.title, categoria: p.category || "POP", observacao: p.description || "",
        versao: p.version || "", nomeArquivo: p.fileName, tamanho: p.fileSize, deps: p.departmentIds || [],
        data: dataCurta(p.createdAtUtc), arquivado: p.status === "archived", status: p.status
    };
}

async function carregar() {
    try {
        const user = await window.usuario;
        admin = user.role === "admin";
        const [pops, todos, meus, ls, cs] = await Promise.all([
            api("GET", "/api/pops"), api("GET", "/api/departments"),
            admin ? null : api("GET", "/api/me/departments"),
            api("GET", "/api/links"), api("GET", "/api/phones")
        ]);
        const visiveis = admin ? todos.filter(d => d.isActive) : meus.filter(d => d.isActive);
        departamentos = visiveis.map(d => ({ id: d.id, nome: d.name, icone: d.icon, codigo: d.code }))
            .sort((a, b) => a.nome.localeCompare(b.nome, "pt-BR"));
        documentos = pops.map(traduzir);
        links = ls;
        contatos = cs;
        Object.keys(detalhes).forEach(k => delete detalhes[k]);
        // ?pop=ID: abre o departamento do POP pedido e rola até ele (só na primeira carga)
        const alvo = popPedido && documentos.find(d => d.id === popPedido);
        popPedido = null;
        if (alvo) {
            const dep = alvo.deps.find(id => departamentos.some(x => x.id === id));
            if (dep) setorAtual = dep;
            filtroAtual = alvo.arquivado ? "arquivados" : "";
        }
        if (!departamentos.some(d => d.id === setorAtual)) setorAtual = departamentos.length ? departamentos[0].id : null;
        desenhar();
        const linha = alvo && document.querySelector('.documento[data-id="' + alvo.id + '"]');
        if (linha) {
            linha.classList.add("item-destaque");
            linha.scrollIntoView({ block: "center" });
        }
    } catch (e) {
        mensagemVazia.hidden = false;
        mensagemVazia.textContent = e.message;
    }
}

async function carregarDetalhes(id) {
    if (!detalhes[id]) {
        const [ls, cs, itens] = await Promise.all([
            api("GET", "/api/pops/" + id + "/links"), api("GET", "/api/pops/" + id + "/phones"),
            api("GET", "/api/pops/" + id + "/standard-checks")
        ]);
        detalhes[id] = { links: ls, contatos: cs, itens: itens.sort((a, b) => a.checkOrder - b.checkOrder) };
    }
    return detalhes[id];
}

/* ---------- Desenho ---------- */

function icone(nome) {
    const i = el("i", "bi " + (/^bi-[a-z0-9-]+$/.test(nome || "") ? nome : "bi-folder"));
    i.setAttribute("aria-hidden", "true");
    return i;
}

// Menu ⋮ (details nativo); itens = [[rótulo, ação, perigo?]]
function menuAcoes(rotulo, id, itens) {
    const det = el("details", "menu-acoes");
    det.setAttribute("data-so-admin", "");
    const sum = el("summary");
    sum.setAttribute("aria-label", rotulo);
    sum.appendChild(icone("bi-three-dots-vertical"));
    const ul = el("ul");
    itens.forEach(([texto, acao, perigo]) => {
        const b = el("button", perigo ? "menu-perigo" : "", texto);
        b.type = "button";
        b.dataset.acao = acao;
        b.dataset.id = id;
        const li = el("li");
        li.appendChild(b);
        ul.appendChild(li);
    });
    det.append(sum, ul);
    return det;
}

function plural(n, palavra) {
    return n + " " + palavra + (n === 1 ? "" : "s");
}

function setor() {
    return departamentos.find(d => d.id === setorAtual);
}

function desenhar() {
    renderizarSetores();
    renderizarFiltros();
    renderizarDocumentos();
    tituloSetor.textContent = setor() ? setor().nome : "Nenhum departamento";
    $("btn-adicionar-documento").disabled = !setorAtual;
}

function renderizarSetores() {
    grade.replaceChildren();
    departamentos.forEach(dep => {
        const item = el("div", "setor-item");
        const botao = el("button", "setor" + (dep.id === setorAtual ? " selecionado" : ""));
        botao.type = "button";
        botao.dataset.setor = dep.id;
        botao.setAttribute("aria-pressed", String(dep.id === setorAtual));
        const ic = el("span", "icone-setor");
        ic.appendChild(icone(dep.icone));
        const total = documentos.filter(d => d.deps.includes(dep.id) && !d.arquivado).length;
        botao.append(ic, el("span", "nome-setor", dep.nome), el("span", "contador", plural(total, "documento")));
        item.append(botao, menuAcoes("Ações do departamento " + dep.nome, dep.id, [
            ["Editar", "editar-departamento"],
            ["Desativar", "excluir-departamento", true]
        ]));
        grade.appendChild(item);
    });
    const novo = el("button", "setor setor--novo");
    novo.type = "button";
    novo.id = "btn-novo-departamento";
    novo.setAttribute("data-so-admin", "");
    const ic = el("span", "icone-setor");
    ic.appendChild(icone("bi-plus-lg"));
    novo.append(ic, el("span", "nome-setor", "Novo departamento"));
    grade.appendChild(novo);
}

function renderizarFiltros() {
    const arquivados = documentos.filter(d => d.deps.includes(setorAtual) && d.arquivado).length;
    filtrosDocumento.replaceChildren();
    [["", "Todos"], ["arquivados", "Arquivados (" + arquivados + ")"]].forEach(([valor, texto]) => {
        const b = el("button", "ferr-filtro" + (valor === "arquivados" ? " filtro-arquivados" : ""), texto);
        b.type = "button";
        b.dataset.filtro = valor;
        if (valor) b.setAttribute("data-so-admin", "");
        b.setAttribute("aria-pressed", String(valor === filtroAtual));
        filtrosDocumento.appendChild(b);
    });
}

function renderizarDocumentos() {
    const termo = pesquisaDocumento.value.trim().toLocaleLowerCase("pt-BR");
    const verArquivados = filtroAtual === "arquivados";
    const filtrados = documentos.filter(d =>
        d.deps.includes(setorAtual) && d.arquivado === verArquivados &&
        [d.nome, d.categoria, d.observacao, d.nomeArquivo].join(" ").toLocaleLowerCase("pt-BR").includes(termo)
    ).sort((a, b) => a.nome.localeCompare(b.nome, "pt-BR"));

    listaDocumentos.replaceChildren();
    mensagemVazia.hidden = filtrados.length > 0;
    mensagemVazia.replaceChildren(!setorAtual ? (admin ? "Crie um departamento para começar." : "Você ainda não está em nenhum departamento.")
        : termo ? "Nenhum documento corresponde à sua pesquisa."
        : verArquivados ? "Nenhum documento arquivado neste departamento."
        : "Ainda não há documentos aqui.");
    if (!admin && !termo) {
        const pedir = el("a", "", "Peça pelo Feedback");
        pedir.href = "feedback.html?assunto=" + encodeURIComponent("Pedido de POP" + (setor() ? " (" + setor().nome + ")" : ""));
        mensagemVazia.append(document.createElement("br"), "Precisa de um POP? ", pedir, ".");
    }
    filtrados.forEach(d => listaDocumentos.appendChild(criarLinhaDocumento(d)));
}

function formatarTamanho(bytes) {
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
}

function linkAcao(texto, href, iconeNome) {
    const a = el("a", "acao-documento");
    a.href = href;
    a.append(icone(iconeNome), " " + texto);
    return a;
}

function criarLinhaDocumento(d) {
    const linha = el("article", "documento dado-js" + (d.arquivado ? " documento--arquivado" : ""));
    linha.dataset.id = d.id;
    const ic = el("div", "icone-arquivo");
    ic.appendChild(icone("bi-file-earmark-text"));

    const info = el("div", "detalhes-documento");
    const descricao = el("p");
    const partes = [d.nomeArquivo ? d.nomeArquivo + " · " + formatarTamanho(d.tamanho) : "Sem arquivo", "Adicionado em " + d.data];
    descricao.append(el("span", "etiqueta-tipo", d.categoria), document.createTextNode(partes.join(" · ")));
    info.append(el("h3", "", d.nome), descricao);
    if (d.observacao) info.appendChild(el("p", "", d.observacao));

    const acoes = el("div", "acoes-documento");
    if (d.nomeArquivo) {
        const baixar = linkAcao("Abrir / baixar", "/api/pops/" + d.id + "/file", "bi-download");
        acoes.appendChild(baixar);
    }
    if (!d.arquivado) {
        acoes.append(linkAcao("Iniciar checklist", "checklist.html?pop=" + d.id, "bi-check2-square"),
            linkAcao("Feedback", "feedback.html?pop=" + d.id + "&assunto=" + encodeURIComponent("Sobre o POP: " + d.nome), "bi-chat-left-text"));
    }
    acoes.appendChild(menuAcoes("Ações do documento " + d.nome, d.id, [
        ["Editar", "editar-documento"],
        [d.arquivado ? "Desarquivar" : "Arquivar", "arquivar-documento"]
    ]));

    // Dobra: links, contatos e itens do checklist deste POP (carregados ao abrir)
    const dobra = el("details", "dobra-pop");
    dobra.appendChild(el("summary", "", "Links, contatos e checklist"));
    const corpo = el("div", "dobra-corpo");
    dobra.appendChild(corpo);
    dobra.addEventListener("toggle", () => {
        if (!dobra.open || corpo.dataset.pronto) return;
        corpo.textContent = "Carregando…";
        carregarDetalhes(d.id).then(x => {
            corpo.dataset.pronto = "1";
            corpo.replaceChildren(grupoDobra("Links", x.links, l => {
                const a = el("a", "", l.title);
                a.href = /^https?:\/\//i.test(l.url) ? l.url : "#";
                a.target = "_blank";
                a.rel = "noopener noreferrer";
                return a;
            }), grupoDobra("Contatos", x.contatos, c => document.createTextNode(
                [c.name, c.extension && "ramal " + c.extension, c.phoneNumber, c.email].filter(Boolean).join(" · "))),
            grupoDobra("Itens do checklist", x.itens, i => document.createTextNode(i.checkText), "ol"));
        }).catch(e => { corpo.textContent = e.message; });
    });

    linha.append(ic, info, acoes, dobra);
    return linha;
}

function grupoDobra(titulo, itens, criar, tag) {
    const sec = el("section", "dobra-grupo");
    sec.appendChild(el("h4", "", titulo));
    if (!itens.length) { sec.appendChild(el("p", "muted", "Nenhum.")); return sec; }
    const lista = el(tag || "ul");
    itens.forEach(x => { const li = el("li"); li.appendChild(criar(x)); lista.appendChild(li); });
    sec.appendChild(lista);
    return sec;
}

/* ---------- Documento (admin) ---------- */
function acharDocumento(id) {
    return documentos.find(d => String(d.id) === String(id));
}

function caixa(nome, valor, rotulo, marcado) {
    const label = el("label", "vinculo");
    const input = el("input");
    input.type = "checkbox";
    input.name = nome;
    input.value = valor;
    input.checked = marcado;
    label.append(input, " " + rotulo);
    label.dataset.busca = rotulo.toLocaleLowerCase("pt-BR");
    return label;
}

function desenharVinculos(marcadosLinks, marcadosContatos) {
    vinculosLista.replaceChildren();
    const gl = el("fieldset", "vinculo-grupo");
    gl.appendChild(el("legend", "", "Links"));
    links.forEach(l => gl.appendChild(caixa("link", l.id, l.title, marcadosLinks.includes(l.id))));
    if (!links.length) gl.appendChild(el("p", "muted", "Nenhum link cadastrado na Central de Links."));
    const gc = el("fieldset", "vinculo-grupo");
    gc.appendChild(el("legend", "", "Contatos"));
    contatos.forEach(c => gc.appendChild(caixa("contato", c.id, c.name + (c.department ? " (" + c.department + ")" : ""), marcadosContatos.includes(c.id))));
    if (!contatos.length) gc.appendChild(el("p", "muted", "Nenhum contato na Lista telefônica."));
    vinculosLista.append(gl, gc);
}

vinculosBusca.addEventListener("input", () => {
    const termo = vinculosBusca.value.trim().toLocaleLowerCase("pt-BR");
    vinculosLista.querySelectorAll(".vinculo").forEach(l => { l.hidden = !!termo && !l.dataset.busca.includes(termo); });
});

async function abrirModalDocumento(d) {
    formDocumento.reset();
    $("documento-mensagem").textContent = "";
    $("modal-documento-titulo").textContent = d ? "Editar documento" : "Adicionar documento";
    $("documento-id").value = d ? d.id : "";
    departamentoDocumento.replaceChildren();
    departamentos.forEach(dep => {
        const o = el("option", "", dep.nome);
        o.value = dep.id;
        departamentoDocumento.appendChild(o);
    });
    departamentoDocumento.value = setorAtual;
    arquivoAtual = d && d.nomeArquivo ? { nome: d.nomeArquivo, tamanho: d.tamanho } : null;
    mostrarAnexo();
    let x = { links: [], contatos: [], itens: [] };
    if (d) {
        // Sem os vínculos e itens atuais o formulário abriria vazio e Salvar apagaria tudo: não abre.
        try { x = await carregarDetalhes(d.id); } catch (e) { avisar("Não foi possível abrir o documento: " + e.message); return; }
        nomeDocumento.value = d.nome;
        formDocumento.elements.categoria.value = d.categoria;
        observacaoDocumento.value = d.observacao;
    }
    itensChecklist.value = x.itens.map(i => i.checkText).join("\n");
    vinculosBusca.value = "";
    desenharVinculos(x.links.map(l => l.id), x.contatos.map(c => c.id));
    modalDocumento.showModal();
    nomeDocumento.focus();
}

async function enviarArquivo(id, arquivo) {
    const dados = new FormData();
    dados.append("file", arquivo);
    const r = await fetch("/api/pops/" + id + "/file", { method: "PUT", body: dados });
    const corpo = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(corpo.error || "Erro ao enviar o arquivo (" + r.status + ").");
}

// Liga/desliga vínculos para chegar ao conjunto marcado
async function sincronizar(atuais, desejados, criar, corpo, remover) {
    for (const v of desejados) if (!atuais.includes(v)) await api("POST", criar, corpo(v));
    for (const v of atuais) if (!desejados.includes(v)) await api("DELETE", remover(v));
}

// Itens: linhas iguais mantêm o id, e uma linha só corrigida (mesma posição) também,
// para os checklists abertos não perderem as marcações. O resto é criado ou apagado.
async function salvarItens(id, existentes, linhas) {
    const livres = existentes.slice();
    const par = linhas.map(t => { const k = livres.findIndex(c => c.checkText === t); return k >= 0 ? livres.splice(k, 1)[0] : null; });
    linhas.forEach((t, i) => {
        if (par[i]) return;
        const k = livres.findIndex(c => c.checkOrder === i + 1);
        if (k >= 0) par[i] = livres.splice(k, 1)[0];
    });
    for (let i = 0; i < linhas.length; i++) {
        const c = par[i];
        if (!c) await api("POST", "/api/pops/" + id + "/standard-checks", { checkText: linhas[i], checkOrder: i + 1 });
        else if (c.checkText !== linhas[i] || c.checkOrder !== i + 1) await api("PUT", "/api/standard-checks/" + c.id, { checkText: linhas[i], checkOrder: i + 1 });
    }
    for (const c of livres) await api("DELETE", "/api/standard-checks/" + c.id);
}

const TIPOS = [".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".odt", ".ods", ".txt", ".png", ".jpg", ".jpeg"];
function problemaArquivo(arquivo) {
    const ext = (arquivo.name.match(/\.[^.]+$/) || [""])[0].toLowerCase();
    if (!TIPOS.includes(ext)) return "Use um arquivo PDF, do Office, de texto ou imagem.";
    if (arquivo.size > 20 * 1024 * 1024) return "O arquivo passa de 20 MB.";
    return "";
}

formDocumento.addEventListener("submit", async function (evento) {
    evento.preventDefault();
    const anterior = acharDocumento($("documento-id").value);
    const arquivo = arquivoDocumento.files[0];
    const nome = nomeDocumento.value.trim();
    const mensagem = $("documento-mensagem");
    if (!nome) { mensagem.textContent = "Informe o nome do documento."; nomeDocumento.focus(); return; }
    if (arquivo && problemaArquivo(arquivo)) { mensagem.textContent = problemaArquivo(arquivo); return; }
    const botao = formDocumento.querySelector("button[type=submit]");
    botao.disabled = true;
    mensagem.textContent = "Salvando…";
    try {
        const corpo = { title: nome, description: observacaoDocumento.value.trim(), category: formDocumento.elements.categoria.value,
                        version: anterior ? anterior.versao : "", status: anterior ? anterior.status : "published" };
        const id = anterior ? anterior.id : (await api("POST", "/api/pops", corpo)).id;
        $("documento-id").value = id; // se algo falhar depois, salvar de novo edita este POP em vez de criar outro
        if (anterior) await api("PUT", "/api/pops/" + id, corpo);
        // Departamento antes do arquivo: se o envio falhar, o POP já aparece na lista para tentar de novo
        const dep = Number(departamentoDocumento.value);
        const antigos = anterior ? anterior.deps : [];
        if (!antigos.includes(dep)) await api("POST", "/api/pop-departments", { popId: id, departmentId: dep });
        if (anterior && setorAtual !== dep && antigos.includes(setorAtual)) await api("DELETE", "/api/pops/" + id + "/departments/" + setorAtual);
        if (arquivo) await enviarArquivo(id, arquivo);
        const x = anterior ? await carregarDetalhes(id) : { links: [], contatos: [], itens: [] };
        const marcados = nome => Array.from(vinculosLista.querySelectorAll("input[name=" + nome + "]:checked")).map(i => Number(i.value));
        await sincronizar(x.links.map(l => l.id), marcados("link"), "/api/pop-links",
            v => ({ popId: id, linkId: v }), v => "/api/pops/" + id + "/links/" + v);
        await sincronizar(x.contatos.map(c => c.id), marcados("contato"), "/api/pop-phones",
            v => ({ popId: id, phoneId: v }), v => "/api/pops/" + id + "/phones/" + v);
        await salvarItens(id, x.itens, itensChecklist.value.split("\n").map(s => s.trim()).filter(Boolean));
        modalDocumento.close();
        setorAtual = dep;
        avisar(anterior ? "Documento atualizado." : "Documento adicionado.");
        await carregar();
    } catch (e) {
        mensagem.textContent = e.message; // o modal fica aberto para corrigir; a lista mostra o que já foi salvo
        await carregar();
    } finally {
        botao.disabled = false;
    }
});

/* Arquivo: a área tracejada vira um cartão "anexado" assim que há um arquivo (novo ou o atual).
   O envio de verdade acontece no Salvar. */
const zona = $("zona-arquivo"), anexo = $("anexo");
let arquivoAtual = null; // { nome, tamanho } do arquivo já salvo no POP em edição

function mostrarAnexo() {
    const novo = arquivoDocumento.files[0];
    const f = novo ? { nome: novo.name, tamanho: novo.size } : arquivoAtual;
    zona.hidden = !!f;
    anexo.hidden = !f;
    if (!f) return;
    $("anexo-nome").textContent = f.nome;
    $("anexo-info").textContent = "Anexado · " + formatarTamanho(f.tamanho) + (novo ? "" : " · arquivo atual");
    $("anexo-remover").hidden = !novo; // o arquivo já salvo só pode ser trocado
    anexo.classList.remove("anexo--entrando");
    void anexo.offsetWidth; // reinicia a animação de entrada
    anexo.classList.add("anexo--entrando");
}

arquivoDocumento.addEventListener("change", function () {
    const arquivo = arquivoDocumento.files[0];
    const problema = arquivo && problemaArquivo(arquivo);
    $("documento-mensagem").textContent = problema || "";
    if (problema) arquivoDocumento.value = "";
    mostrarAnexo();
});
$("anexo-trocar").addEventListener("click", () => arquivoDocumento.click());
$("anexo-remover").addEventListener("click", function () {
    arquivoDocumento.value = "";
    mostrarAnexo();
});

// Arrastar e soltar (na área vazia ou no cartão, para trocar)
[zona, anexo].forEach(alvo => {
    alvo.addEventListener("dragover", e => { e.preventDefault(); alvo.classList.add("zona-arquivo--ativa"); });
    alvo.addEventListener("dragleave", () => alvo.classList.remove("zona-arquivo--ativa"));
    alvo.addEventListener("drop", function (e) {
        e.preventDefault();
        alvo.classList.remove("zona-arquivo--ativa");
        if (e.dataTransfer.files.length) {
            arquivoDocumento.files = e.dataTransfer.files;
            arquivoDocumento.dispatchEvent(new Event("change"));
        }
    });
});

async function alternarArquivo(d) {
    try {
        if (d.arquivado) {
            await api("PUT", "/api/pops/" + d.id, { title: d.nome, description: d.observacao, category: d.categoria, version: d.versao, status: "published" });
            avisar("Documento desarquivado.");
        } else {
            await api("POST", "/api/pops/" + d.id + "/archive");
            avisar("Documento arquivado.");
        }
    } catch (e) { avisar(e.message); }
    carregar();
}

/* ---------- Departamentos (admin) ---------- */
function abrirModalDepartamento(dep) {
    formDepartamento.reset();
    $("departamento-mensagem").textContent = "";
    $("modal-departamento-titulo").textContent = dep ? "Editar departamento" : "Novo departamento";
    $("departamento-original").value = dep ? dep.id : "";
    $("departamento-nome").value = dep ? dep.nome : "";
    formDepartamento.elements["departamento-icone"].value = dep ? dep.icone : "bi-briefcase";
    modalDepartamento.showModal();
    $("departamento-nome").focus();
}

formDepartamento.addEventListener("submit", async function (evento) {
    evento.preventDefault();
    const id = Number($("departamento-original").value) || null;
    const nome = $("departamento-nome").value.trim().replace(/\s+/g, " ");
    const mensagem = $("departamento-mensagem");
    if (!nome) { mensagem.textContent = "Informe o nome do departamento."; return; }
    if (departamentos.some(d => d.nome.toLowerCase() === nome.toLowerCase() && d.id !== id)) {
        mensagem.textContent = "Já existe um departamento com esse nome.";
        return;
    }
    // Sem ícone marcado (o atual não está entre as opções), a edição mantém o ícone que já existe
    const icone = formDepartamento.elements["departamento-icone"].value || undefined;
    try {
        if (id) await api("PUT", "/api/departments/" + id, { name: nome, code: departamentos.find(d => d.id === id).codigo, isActive: true, icon: icone });
        else await api("POST", "/api/departments", { name: nome, icon: icone || "bi-folder" });
        modalDepartamento.close();
        avisar(id ? "Departamento atualizado." : "Departamento criado.");
        await carregar();
        if (!id) { const novo = departamentos.find(d => d.nome === nome); if (novo) { setorAtual = novo.id; desenhar(); } }
    } catch (e) { mensagem.textContent = e.message; }
});

function pedirExclusaoDepartamento(id) {
    const dep = departamentos.find(d => String(d.id) === String(id));
    departamentoParaExcluir = dep;
    $("departamento-excluir-titulo").textContent = 'Desativar "' + dep.nome + '"?';
    $("departamento-excluir-aviso").textContent = "O departamento sai da lista e os POPs dele deixam de aparecer para os colaboradores. " +
        "Nenhum POP é apagado.";
    $("modal-departamento-excluir").showModal();
}

$("departamento-confirmar-exclusao").addEventListener("click", async function () {
    const dep = departamentoParaExcluir;
    try {
        await api("PUT", "/api/departments/" + dep.id, { name: dep.nome, code: dep.codigo, isActive: false });
        $("modal-departamento-excluir").close();
        avisar('Departamento "' + dep.nome + '" desativado.');
    } catch (e) { avisar(e.message); }
    carregar();
});

/* ---------- Cliques ---------- */
$("btn-adicionar-documento").addEventListener("click", () => abrirModalDocumento(null));
pesquisaDocumento.addEventListener("input", renderizarDocumentos);

filtrosDocumento.addEventListener("click", function (e) {
    const b = e.target.closest("button[data-filtro]");
    if (!b) return;
    filtroAtual = b.dataset.filtro;
    renderizarFiltros();
    renderizarDocumentos();
});

document.addEventListener("click", function (e) {
    document.querySelectorAll(".menu-acoes[open]").forEach(d => { if (!d.contains(e.target)) d.open = false; });

    const s = e.target.closest("button.setor[data-setor]");
    if (s) {
        setorAtual = Number(s.dataset.setor);
        filtroAtual = "";
        pesquisaDocumento.value = "";
        desenhar();
        return;
    }
    if (e.target.closest("#btn-novo-departamento")) { abrirModalDepartamento(null); return; }

    const b = e.target.closest("button[data-acao]");
    if (b) {
        const menu = b.closest("details");
        if (menu) menu.open = false;
        const doc = acharDocumento(b.dataset.id);
        switch (b.dataset.acao) {
            case "editar-documento": if (doc) abrirModalDocumento(doc); break;
            case "arquivar-documento": if (doc) alternarArquivo(doc); break;
            case "editar-departamento": abrirModalDepartamento(departamentos.find(d => String(d.id) === b.dataset.id)); break;
            case "excluir-departamento": pedirExclusaoDepartamento(b.dataset.id); break;
        }
        return;
    }
});

carregar();
