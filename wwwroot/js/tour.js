/* tour.js — tour guiado da página atual (item "Tutorial" do menu). Sem bibliotecas.
   Escurece a página, destaca um elemento por vez e explica num balão (Anterior / Próximo / Fechar).
   Passos cujo elemento não existe ou está escondido (ex.: botões só de admin) são pulados.
   No Hub, abre sozinho na primeira visita (lembrado no localStorage deste navegador). */
(function () {
    'use strict';

    // alvo = seletor; perto = destacar o ancestral mais próximo com esse seletor (para listas que podem estar vazias)
    var PASSOS = {
        index: [
            { alvo: '#menu-lateral .menu-nav', texto: 'Este é o menu. Cada área do portal está aqui; no celular, ele abre pelo botão ☰ no topo.' },
            { alvo: '#stat-checklists', perto: '.hub-stats, section', texto: 'Seus números: checklists abertos, POPs disponíveis para você e links cadastrados.' },
            { alvo: '#lista-pops-recentes', perto: 'section, .panel', texto: 'Os POPs publicados mais recentes dos seus departamentos.' },
            { alvo: '#lista-continuar', perto: 'section, .panel', texto: 'Checklists que você começou e ainda não concluiu. Clique para continuar.' },
            { alvo: '#header-usuario', texto: 'Sua conta: foto, troca de senha e sair. O tour de cada página fica em Tutorial, aqui no menu.' }
        ],
        centralpop: [
            { alvo: '#grade-setores', texto: 'Escolha o departamento. Você vê os departamentos de que faz parte.' },
            { alvo: '#pesquisa-documento', texto: 'Busque um documento pelo nome, classificação ou observação.' },
            { alvo: '#lista-documentos', perto: '.panel', texto: 'Cada POP: abra o arquivo, inicie um checklist ou mande feedback sobre ele. Em "Links, contatos e checklist" você vê o que o POP usa.' },
            { alvo: '#btn-adicionar-documento', texto: 'Admins adicionam POPs aqui, com arquivo, links, contatos e os itens do checklist.' }
        ],
        checklist: [
            { alvo: '#form-tarefa', texto: 'Anote as tarefas do seu dia. Elas ficam salvas na sua conta.' },
            { alvo: '.progresso-tarefas', texto: 'Acompanhe quanto do dia já foi feito. "Desmarcar todas" recomeça a lista.' },
            { alvo: '#form-checklist-pop', texto: 'Escolha um POP para seguir o passo a passo dele. O texto ajuda a lembrar para quê (ex.: o cliente).' },
            { alvo: '#lista-checklists', perto: '.panel', texto: 'Marque os itens conforme fizer e clique em Concluir no fim.' }
        ],
        centrallink: [
            { alvo: '#pesquisa', texto: 'Busque um link por título, descrição, assunto ou tag.' },
            { alvo: '#filtros', perto: 'aside', texto: 'Marque filtros para ver só os links com essas tags.' },
            { alvo: '#listaLinks', texto: 'Clique no título para abrir o site numa nova aba.' }
        ],
        listatelefonica: [
            { alvo: '#busca-contato', texto: 'Busque por nome, ramal ou telefone.' },
            { alvo: '#filtros-contato', perto: 'aside', texto: 'Filtre os contatos pelas tags.' },
            { alvo: '#lista-contatos', texto: 'Cada cartão mostra ramal, telefone, e-mail e departamento.' }
        ],
        ferramentas: [
            { alvo: '#busca-ferramenta', texto: 'Ache uma ferramenta pelo nome ou pela descrição.' },
            { alvo: '#lista-recentes', perto: 'section', texto: 'As ferramentas que você mais abre ficam aqui em cima.' },
            { alvo: '#lista-ferramentas', perto: 'section', texto: 'Todas as ferramentas, com filtro por categoria. Clique para abrir.' },
            { alvo: '#btn-adicionar-ferramenta', texto: 'Qualquer pessoa pode adicionar uma ferramenta; só quem criou (ou um admin) edita.' }
        ],
        colaboradores: [
            { alvo: '.abas', texto: 'Admins alternam entre a lista de colaboradores e os departamentos.' },
            { alvo: '#busca-funcionario', texto: 'Busque um colaborador por nome ou e-mail.' },
            { alvo: '#painel-setores', texto: 'Seus departamentos e os colegas de cada um.' }
        ],
        feedback: [
            { alvo: 'form.formulario', texto: 'Mande uma sugestão, um problema ou peça um POP novo.' },
            { alvo: '#lista-feedback', perto: 'section', texto: 'Seus feedbacks e as respostas da administração.' }
        ]
    };

    var pagina = (location.pathname.split('/').pop() || 'index.html').replace(/\.html$/, '') || 'index';
    var reduzido = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var passos = [], atual = 0, fundo, foco, balao, origem;


    function alvoDe(p) {
        var e = document.querySelector(p.alvo);
        if (e && p.perto) e = e.closest(p.perto) || e;
        return e;
    }

    function visivel(e) {
        if (!e) return false;
        var r = e.getBoundingClientRect();
        return r.width > 0 && r.height > 0 && r.right > 0 && r.left < window.innerWidth;
    }

    function posicionar() {
        if (!balao) return; // o timer pós-rolagem pode disparar depois de fechar
        var alvo = alvoDe(passos[atual]);
        if (!alvo) return fechar();
        var r = alvo.getBoundingClientRect(), m = 8;
        foco.style.top = (r.top - m) + 'px';
        foco.style.left = (r.left - m) + 'px';
        foco.style.width = (r.width + 2 * m) + 'px';
        foco.style.height = (r.height + 2 * m) + 'px';
        var b = balao.getBoundingClientRect(), margem = 16;
        var cabeAbaixo = r.bottom + m + 12 + b.height < window.innerHeight - margem;
        var topo = cabeAbaixo ? r.bottom + m + 12 : Math.max(margem, r.top - m - 12 - b.height);
        var esquerda = Math.min(Math.max(margem, r.left), window.innerWidth - b.width - margem);
        balao.style.top = topo + 'px';
        balao.style.left = Math.max(margem, esquerda) + 'px';
    }

    function mostrar(i) {
        atual = i;
        var p = passos[i];
        balao.querySelector('.tour-contador').textContent = (i + 1) + ' de ' + passos.length;
        balao.querySelector('.tour-texto').textContent = p.texto;
        balao.querySelector('[data-tour-voltar]').disabled = i === 0;
        balao.querySelector('[data-tour-avancar]').textContent = i === passos.length - 1 ? 'Concluir' : 'Próximo';
        alvoDe(p).scrollIntoView({ block: 'center', behavior: reduzido ? 'auto' : 'smooth' });
        posicionar();
        setTimeout(posicionar, reduzido ? 0 : 350); // depois da rolagem suave
        balao.querySelector('[data-tour-avancar]').focus();
    }

    function teclas(e) {
        if (e.key === 'Escape') fechar();
        else if (e.key === 'ArrowRight' && atual < passos.length - 1) mostrar(atual + 1);
        else if (e.key === 'ArrowLeft' && atual > 0) mostrar(atual - 1);
        else if (e.key === 'Tab') { // o foco fica dentro do balão enquanto o tour está aberto
            var botoes = Array.prototype.filter.call(balao.querySelectorAll('button'), function (b) { return !b.disabled; });
            var i = botoes.indexOf(document.activeElement);
            e.preventDefault();
            botoes[(i + (e.shiftKey ? -1 : 1) + botoes.length) % botoes.length].focus();
        }
    }

    function fechar() {
        if (!balao) return;
        fundo.remove(); foco.remove(); balao.remove();
        fundo = foco = balao = null;
        document.removeEventListener('keydown', teclas);
        window.removeEventListener('resize', posicionar);
        window.removeEventListener('scroll', posicionar, true);
        if (origem && origem.focus) origem.focus();
    }

    function botao(texto, attr, classe) {
        var b = el('button', 'button button-pequeno ' + classe, texto);
        b.type = 'button';
        b.setAttribute(attr, '');
        return b;
    }

    function iniciar() {
        fechar();
        passos = (PASSOS[pagina] || []).filter(function (p) { return visivel(alvoDe(p)); });
        if (!passos.length) return;
        origem = document.activeElement;
        fundo = el('div', 'tour-fundo'); // pega os cliques fora do balão (a sombra do foco não pega)
        foco = el('div', 'tour-foco');
        foco.setAttribute('aria-hidden', 'true');
        balao = el('div', 'tour-balao');
        balao.setAttribute('role', 'dialog');
        balao.setAttribute('aria-modal', 'true');
        balao.setAttribute('aria-label', 'Tutorial desta página');
        var acoes = el('div', 'tour-acoes');
        acoes.append(botao('Fechar', 'data-tour-fechar', 'button-light tour-fechar'), botao('Anterior', 'data-tour-voltar', 'button-light'),
            botao('Próximo', 'data-tour-avancar', 'button-primary'));
        balao.append(el('p', 'tour-contador'), el('p', 'tour-texto'), acoes);
        balao.addEventListener('click', function (e) {
            if (e.target.closest('[data-tour-fechar]')) fechar();
            else if (e.target.closest('[data-tour-voltar]')) mostrar(atual - 1);
            else if (e.target.closest('[data-tour-avancar]')) { if (atual < passos.length - 1) mostrar(atual + 1); else fechar(); }
        });
        fundo.addEventListener('click', fechar);
        document.body.append(fundo, foco, balao);
        document.addEventListener('keydown', teclas);
        window.addEventListener('resize', posicionar);
        window.addEventListener('scroll', posicionar, true);
        mostrar(0);
    }

    document.addEventListener('click', function (e) {
        var link = e.target.closest('a[data-tour]');
        if (!link) return;
        e.preventDefault();
        var fundo = document.getElementById('menu-fundo'); // no celular, fecha o menu antes
        if (fundo && !fundo.hidden) fundo.click();
        iniciar();
    });

    // Primeira visita ao Hub: o tour abre sozinho quando os números do Hub chegam (até 5 s);
    // só fica marcado como visto se ele de fato abriu.
    if (pagina === 'index') {
        var visto = true;
        try { visto = localStorage.getItem('frcont-tour-visto') === '1'; } catch (e) { /* sem storage: não abre sozinho */ }
        if (!visto) window.addEventListener('load', function () {
            var t0 = Date.now();
            (function esperar() {
                var numero = document.getElementById('stat-pops');
                if (numero && numero.textContent.trim() === '–' && Date.now() - t0 < 5000) return setTimeout(esperar, 200);
                iniciar();
                if (balao) { try { localStorage.setItem('frcont-tour-visto', '1'); } catch (e) { /* ok */ } }
            })();
        });
    }
})();
