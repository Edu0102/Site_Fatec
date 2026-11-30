/* menu.js — barra do celular + menu lateral + menu do usuário, iguais em todas as páginas.
   Uso (no começo do <body>, SEM defer, para o menu aparecer junto com a página):
     <script src="/js/menu.js" data-titulo="Lista telefônica"></script>
   O navegador guarda este arquivo em cache; um item novo de menu é editado só aqui. */
(function () {
    'use strict';

    var ITENS = [
        ['/', 'Início'],
        ['/html/checklist.html', 'Checklist'],
        ['/html/centralpop.html', 'POPs'],
        ['/html/centrallink.html', 'Central Links'],
        ['/html/listatelefonica.html', 'Lista telefônica'],
        ['/html/ferramentas.html', 'Ferramentas'],
        ['/html/colaboradores.html', 'Colaboradores'],
        ['/html/feedback.html', 'Feedback']
    ];

    var script = document.currentScript;
    var titulo = script.getAttribute('data-titulo') || '';
    var aqui = location.pathname === '/index.html' ? '/' : location.pathname;

    function escapar(texto) {
        return texto.replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; });
    }

    var links = ITENS.map(function (item) {
        var atual = item[0] === aqui ? ' aria-current="page"' : '';
        return '<li><a class="menu-link" href="' + item[0] + '"' + atual + '>' + item[1] + '</a></li>';
    }).join('');

    script.insertAdjacentHTML('beforebegin',
        '<div class="topo-mobile">' +
            '<button type="button" class="menu-toggle" id="menu-abrir" aria-controls="menu-lateral" aria-expanded="false" aria-label="Abrir menu">' +
                '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" d="M4 7h16M4 12h16M4 17h16"/></svg>' +
            '</button>' +
            '<span class="topo-titulo">' + escapar(titulo) + '</span>' +
        '</div>' +
        '<div class="menu-fundo" id="menu-fundo" hidden></div>' +
        '<aside class="menu-lateral" id="menu-lateral">' +
            '<a class="header-logo menu-marca" href="/"><img class="logo-img" src="/assets/Logo.svg" alt="F.R.Cont"></a>' +
            '<nav class="menu-nav" aria-label="Principal"><ul class="menu-lista">' + links + '</ul></nav>' +
            '<div class="menu-usuario">' +
                '<div class="header-usuario" id="header-usuario">' +
                    '<button type="button" class="usuario-botao" id="usuario-botao" aria-haspopup="true" aria-expanded="false" aria-controls="usuario-menu">' +
                        '<span class="avatar" id="usuario-foto"><svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M12 12a5 5 0 1 0 0-10 5 5 0 0 0 0 10Zm0 2c-4.4 0-8 2.2-8 5v1h16v-1c0-2.8-3.6-5-8-5Z"/></svg></span>' +
                        '<span class="usuario-info"><span class="usuario-nome" id="usuario-nome">Nome do colaborador</span></span>' +
                        '<svg class="usuario-seta" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" d="m6 9 6 6 6-6"/></svg>' +
                    '</button>' +
                    '<ul class="usuario-menu" id="usuario-menu" hidden>' +
                        '<li><button type="button" id="menu-tema">Tema escuro</button></li>' +
                        '<li><button type="button" id="menu-senha">Alterar senha</button></li>' +
                        '<li><a href="#" data-tour>Tutorial</a></li>' +
                        '<li class="menu-separado"><a class="menu-sair" id="menu-sair" href="/login.html">Logout</a></li>' +
                    '</ul>' +
                '</div>' +
            '</div>' +
        '</aside>');
})();
