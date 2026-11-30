/* checklist.js — página Checklist, ligada ao backend.
   Esquerda: tarefas pessoais (/api/me/tasks). Direita: checklists de POP (/api/me/checklists),
   título = POP + texto do colaborador. ?pop=<id> já deixa o POP escolhido. Depende de api.js. */
"use strict";

const $ = id => document.getElementById(id);
const formTarefa = $("form-tarefa"), campoTarefa = $("nova-tarefa"), listaTarefas = $("lista-tarefas");
const listaVazia = $("lista-vazia"), mensagemForm = $("mensagem-form");
const formPop = $("form-checklist-pop"), popEscolhido = $("pop-escolhido"), textoChecklist = $("texto-checklist");
const mensagemPop = $("mensagem-pop"), listaChecklists = $("lista-checklists"), listaConcluidos = $("lista-concluidos");


function dataCurta(utc) {
    return new Date(utc).toLocaleDateString("pt-BR", { timeZone: "America/Sao_Paulo" });
}

/* ---------- Tarefas pessoais ---------- */
function atualizarResumo(tarefas) {
    const total = tarefas.length, concluidas = tarefas.filter(t => t.isDone).length;
    const pendentes = total - concluidas, percentual = total ? Math.round(concluidas / total * 100) : 0;
    $("total-tarefas").textContent = total;
    $("tarefas-concluidas").textContent = concluidas;
    $("percentual").textContent = percentual + "%";
    $("barra-preenchida").style.width = percentual + "%";
    $("barra-progresso").setAttribute("aria-valuenow", percentual);
    $("texto-progresso").textContent = total === 0 ? "Adicione tarefas para acompanhar seu progresso."
        : concluidas === total ? "Todas as tarefas foram concluídas. Bom trabalho!"
        : `${concluidas} de ${total} tarefas concluídas; faltam ${pendentes}.`;
    $("desmarcar-todas").disabled = concluidas === 0;
}

async function carregarTarefas() {
    try {
        const tarefas = await api("GET", "/api/me/tasks");
        listaTarefas.replaceChildren();
        tarefas.forEach(t => listaTarefas.appendChild(itemTarefa(t)));
        listaVazia.hidden = tarefas.length !== 0;
        atualizarResumo(tarefas);
    } catch (e) { mensagemForm.textContent = e.message; }
}

function itemTarefa(t) {
    const item = el("li", "task-item dado-js" + (t.isDone ? " done" : ""));
    const caixa = el("input", "task-check");
    caixa.type = "checkbox";
    caixa.checked = t.isDone;
    caixa.setAttribute("aria-label", "Concluir: " + t.text);
    caixa.addEventListener("change", () => api("PUT", "/api/me/tasks/" + t.id, { isDone: caixa.checked })
        .then(carregarTarefas).catch(e => { mensagemForm.textContent = e.message; }));
    const status = el("span", "status " + (t.isDone ? "done" : "pending"), t.isDone ? "Concluída" : "Pendente");
    const remover = el("button", "remove-task", "×");
    remover.type = "button";
    remover.setAttribute("aria-label", "Remover tarefa: " + t.text);
    remover.title = "Remover tarefa";
    remover.addEventListener("click", () => api("DELETE", "/api/me/tasks/" + t.id)
        .then(carregarTarefas).catch(e => { mensagemForm.textContent = e.message; }));
    item.append(caixa, el("span", "task-name", t.text), status, remover);
    return item;
}

formTarefa.addEventListener("submit", evento => {
    evento.preventDefault();
    const texto = campoTarefa.value.trim().replace(/\s+/g, " ");
    if (!texto) { mensagemForm.textContent = "Digite uma descrição para a tarefa."; campoTarefa.focus(); return; }
    mensagemForm.textContent = "";
    api("POST", "/api/me/tasks", { text: texto }).then(() => {
        campoTarefa.value = "";
        campoTarefa.focus();
        return carregarTarefas();
    }).catch(e => { mensagemForm.textContent = e.message; });
});
campoTarefa.addEventListener("input", () => { mensagemForm.textContent = ""; });
$("desmarcar-todas").addEventListener("click", () => api("POST", "/api/me/tasks/reset").then(carregarTarefas)
    .catch(e => { mensagemForm.textContent = e.message; }));

/* ---------- Checklists de POP ---------- */
async function carregarPops() {
    const pops = (await api("GET", "/api/pops")).filter(p => p.status === "published")
        .sort((a, b) => a.title.localeCompare(b.title, "pt-BR"));
    popEscolhido.replaceChildren(new Option("Escolha um POP…", ""));
    pops.forEach(p => popEscolhido.appendChild(new Option(p.title, p.id)));
    const pedido = new URLSearchParams(location.search).get("pop");
    if (pedido && pops.some(p => String(p.id) === pedido)) {
        popEscolhido.value = pedido;
        textoChecklist.focus();
    }
    if (!pops.length) mensagemPop.textContent = "Nenhum POP disponível para você ainda.";
}

function cartaoChecklist(c, completo) {
    const art = el("article", "checklist-pop dado-js" + (c.completedAtUtc ? " checklist-pop--feito" : ""));
    art.id = "checklist-" + c.id;
    const topo = el("div", "checklist-pop-topo");
    const titulo = el("div");
    titulo.append(el("h4", "", c.popTitle), el("p", "muted", c.description || "Sem descrição"));
    const feitos = completo.items.filter(i => i.isChecked).length;
    topo.append(titulo, el("span", "count-tag", c.completedAtUtc ? "Concluído em " + dataCurta(c.completedAtUtc)
        : feitos + " de " + completo.items.length));
    art.appendChild(topo);

    const itens = el("ul", "task-list");
    completo.items.forEach(i => {
        const li = el("li", "task-item" + (i.isChecked ? " done" : ""));
        const caixa = el("input", "task-check");
        caixa.type = "checkbox";
        caixa.checked = i.isChecked;
        caixa.disabled = !!c.completedAtUtc;
        caixa.setAttribute("aria-label", i.checkText);
        caixa.addEventListener("change", () => api("PUT", "/api/checklists/" + c.id + "/items/" + i.standardCheckId, { isChecked: caixa.checked })
            .then(carregarChecklists).catch(e => { mensagemPop.textContent = e.message; }));
        li.append(caixa, el("span", "task-name", i.checkText));
        itens.appendChild(li);
    });
    if (!completo.items.length) itens.appendChild(el("li", "muted", "Este POP ainda não tem itens de checklist."));
    art.appendChild(itens);

    if (!c.completedAtUtc) {
        const acoes = el("div", "checklist-pop-acoes");
        const concluir = el("button", "button button-primary button-pequeno", "Concluir");
        concluir.type = "button";
        concluir.addEventListener("click", () => api("POST", "/api/checklists/" + c.id + "/complete")
            .then(carregarChecklists).catch(e => { mensagemPop.textContent = e.message; }));
        const excluir = el("button", "button button-light button-pequeno button-perigo-claro", "Excluir");
        excluir.type = "button";
        excluir.addEventListener("click", () => api("DELETE", "/api/checklists/" + c.id)
            .then(carregarChecklists).catch(e => { mensagemPop.textContent = e.message; }));
        acoes.append(concluir, excluir);
        art.appendChild(acoes);
    }
    return art;
}

async function carregarChecklists() {
    try {
        const meus = await api("GET", "/api/me/checklists");
        const abertos = meus.filter(c => !c.completedAtUtc), feitos = meus.filter(c => c.completedAtUtc);
        const completos = await Promise.all(abertos.map(c => api("GET", "/api/checklists/" + c.id)));
        listaChecklists.replaceChildren(...abertos.map((c, k) => cartaoChecklist(c, completos[k])));
        $("checklists-vazio").hidden = abertos.length > 0;
        $("checklists-abertos").textContent = abertos.length;
        const dobra = $("concluidos");
        dobra.hidden = feitos.length === 0;
        $("concluidos-titulo").textContent = "Concluídos (" + feitos.length + ")";
        listaConcluidos.replaceChildren();
        delete dobra.dataset.pronto;
        if (dobra.open) mostrarConcluidos();
        dobra._feitos = feitos;
    } catch (e) { mensagemPop.textContent = e.message; }
}

// Os concluídos só carregam os itens quando a dobra é aberta
async function mostrarConcluidos() {
    const dobra = $("concluidos");
    if (dobra.dataset.pronto || !dobra._feitos) return;
    dobra.dataset.pronto = "1";
    const completos = await Promise.all(dobra._feitos.map(c => api("GET", "/api/checklists/" + c.id)));
    listaConcluidos.replaceChildren(...dobra._feitos.map((c, k) => cartaoChecklist(c, completos[k])));
}
$("concluidos").addEventListener("toggle", () => { if ($("concluidos").open) mostrarConcluidos().catch(e => { mensagemPop.textContent = e.message; }); });

formPop.addEventListener("submit", evento => {
    evento.preventDefault();
    if (!popEscolhido.value) { mensagemPop.textContent = "Escolha um POP."; popEscolhido.focus(); return; }
    mensagemPop.textContent = "";
    api("POST", "/api/pops/" + popEscolhido.value + "/checklists", { description: textoChecklist.value.trim() }).then(() => {
        textoChecklist.value = "";
        popEscolhido.value = "";
        history.replaceState(null, "", location.pathname); // tira o ?pop= para não reabrir o mesmo pedido
        return carregarChecklists();
    }).catch(e => { mensagemPop.textContent = e.message; });
});

carregarTarefas();
carregarPops().catch(e => { mensagemPop.textContent = e.message; });
carregarChecklists().then(() => {
    // ?checklist=ID (vindo do Hub): rola até o checklist pedido
    const pedido = new URLSearchParams(location.search).get("checklist");
    const cartao = pedido && document.getElementById("checklist-" + pedido);
    if (cartao) {
        cartao.classList.add("item-destaque");
        cartao.scrollIntoView({ block: "center" });
    }
});
