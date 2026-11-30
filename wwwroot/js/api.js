// Um jeito só de chamar o backend. Inclua antes do script da página:
//   <script src="/js/api.js"></script>
// Uso: const pops = await api("GET", "/api/pops");
//      await api("POST", "/api/feedback", { description: "Texto", popId: 1 });
// Erros: lança Error com a mensagem do backend (data.error); 401 leva para o login.
async function api(method, url, body) {
    var options = { method: method, headers: {} };
    if (body !== undefined) {
        options.headers["Content-Type"] = "application/json";
        options.body = JSON.stringify(body);
    }
    var response = await fetch(url, options);
    var data = await response.json().catch(function () { return {}; });
    if (response.status === 401 && !location.pathname.endsWith("/login.html")) {
        window.location.href = "/login.html";
    }
    if (!response.ok) throw new Error(data.error || "Erro inesperado (" + response.status + ").");
    return data;
}

// Cria um elemento com classe e texto (texto vazio/null fica sem texto). Usado por todas as páginas.
function el(tag, classe, texto) {
    var e = document.createElement(tag);
    if (classe) e.className = classe;
    if (texto !== undefined && texto !== null) e.textContent = texto;
    return e;
}

// Modais: [data-fechar] fecha; clique no fundo também, mas só se o clique COMEÇOU no fundo.
// Assim, arrastar uma seleção de texto para fora do modal não fecha e não perde o que foi digitado.
(function () {
    var inicio = null;
    document.addEventListener("mousedown", function (e) { inicio = e.target; });
    document.addEventListener("click", function (e) {
        var fechar = e.target.closest && e.target.closest("[data-fechar]");
        if (fechar && fechar.closest("dialog")) fechar.closest("dialog").close();
        else if (e.target.tagName === "DIALOG" && inicio === e.target) e.target.close();
    });
})();

// Mensagens do backend (em inglês) em português; o que não estiver aqui aparece como veio.
var TRADUCAO_ERROS = {
    "Forbidden.": "Você não tem permissão para isso.",
    "Enter a valid web address starting with http:// or https://.": "Endereço inválido. No Chrome, abra o site, clique na barra de endereço no topo, copie o link (Ctrl+C) e cole aqui (Ctrl+V).",
    "A link with this address already exists.": "Já existe um link com este endereço.",
    "Link not found.": "Link não encontrado.",
    "Contact not found.": "Contato não encontrado.",
    "Tool not found.": "Ferramenta não encontrada.",
    "This filter already exists.": "Este filtro já existe.",
    "Filter not found.": "Filtro não encontrado.",
    "Filter name is required (max 40 characters).": "Informe o nome do filtro (até 40 caracteres).",
    "Tags must be a list of names up to 40 characters (max 20).": "Use até 20 tags, cada uma com até 40 caracteres.",
    "Title is required (max 150 characters).": "Informe o título (até 150 caracteres).",
    "Name is required (max 100 characters).": "Informe o nome (até 100 caracteres).",
    "Description must have at most 500 characters.": "A descrição pode ter até 500 caracteres.",
    "Description must have at most 120 characters.": "A descrição pode ter até 120 caracteres.",
    "Subject must have at most 100 characters.": "O assunto pode ter até 100 caracteres.",
    "Category must have at most 50 characters.": "A categoria pode ter até 50 caracteres.",
    "Name, email and password are required.": "Preencha nome, e-mail e senha.",
    "Password must have at least 8 characters.": "A senha precisa de pelo menos 8 caracteres.",
    "This email is already registered.": "Este e-mail já está cadastrado.",
    "Name can't be empty.": "Informe o nome.",
    "Enter a valid email.": "Informe um e-mail válido.",
    "You can't change your own role or active status.": "Você não pode mudar o papel nem desativar a sua própria conta.",
    "Role must be admin or basic.": "Papel inválido.",
    "This user is already assigned to the department.": "O colaborador já tem acesso a este departamento.",
    "The end date can't be before the start date.": "A data final não pode ser antes da inicial.",
    "The end date can't be in the past.": "A data final já passou.",
    "Dates must be YYYY-MM-DD.": "Confira as datas informadas.",
    "User not found.": "Colaborador não encontrado.",
    "This user is not in the department.": "O colaborador não está neste departamento.",
    "Department not found.": "Departamento não encontrado.",
    "This department code already exists.": "Já existe um departamento com este código.",
    "File is too large.": "O arquivo é grande demais (máximo 20 MB).",
    "File type not allowed (use PDF, Office, text or image files).": "Use um arquivo PDF, do Office, de texto ou imagem."
};
function traduzir(mensagem) { return TRADUCAO_ERROS[mensagem] || mensagem; }

// Aviso flutuante no rodapé (no lugar de alert()); some sozinho depois de alguns segundos.
function mostrarAviso(texto) {
    var aviso = document.getElementById("aviso-flutuante");
    if (!aviso) {
        aviso = el("p", "aviso-flutuante");
        aviso.id = "aviso-flutuante";
        aviso.setAttribute("role", "alert");
        document.body.appendChild(aviso);
    }
    aviso.textContent = traduzir(texto);
    aviso.hidden = false;
    clearTimeout(mostrarAviso.timer);
    mostrarAviso.timer = setTimeout(function () { aviso.hidden = true; }, 6000);
}
