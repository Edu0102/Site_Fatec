/* seletor-tags.js — escolha de tags nos modais de Link e Contato.
   Mostra as tags existentes como caixas de marcar e um botão "Nova tag" que abre um campo
   (aceita várias separadas por vírgula).
   Uso: var s = seletorTags(divVazia);
        s.definir(["Federal", ...], ["Federal"]);  // existentes, marcadas
        s.valor();                                   // ["Federal", "Nova"] sem repetidas */
function seletorTags(area) {
    'use strict';
    var caixas = document.createElement('div');
    caixas.className = 'seletor-tags-lista';
    var botao = document.createElement('button');
    botao.type = 'button';
    botao.className = 'button button-light button-pequeno';
    botao.innerHTML = '<i class="bi bi-plus-lg" aria-hidden="true"></i> Nova tag';
    var campo = document.createElement('input');
    campo.type = 'text';
    campo.placeholder = 'Nova tag (separe várias por vírgula)';
    campo.autocomplete = 'off';
    campo.setAttribute('aria-label', 'Nova tag');
    campo.hidden = true;
    area.classList.add('seletor-tags');
    area.append(caixas, botao, campo);

    botao.addEventListener('click', function () {
        campo.hidden = false;
        botao.hidden = true;
        campo.focus();
    });

    return {
        definir: function (existentes, marcadas) {
            caixas.textContent = '';
            existentes.concat(marcadas.filter(function (t) { return existentes.indexOf(t) < 0; }))
                .forEach(function (t) {
                    var label = document.createElement('label');
                    label.className = 'chip';
                    var cb = document.createElement('input');
                    cb.type = 'checkbox';
                    cb.value = t;
                    cb.checked = marcadas.indexOf(t) > -1;
                    label.append(cb, ' ' + t);
                    caixas.appendChild(label);
                });
            campo.value = '';
            campo.hidden = true;
            botao.hidden = false;
        },
        valor: function () {
            var lista = Array.prototype.map.call(caixas.querySelectorAll('input:checked'), function (c) { return c.value; })
                .concat(campo.value.split(','));
            var vistas = [];
            return lista.map(function (t) { return t.trim(); }).filter(function (t) {
                var chave = t.toLowerCase();
                if (!t || vistas.indexOf(chave) > -1) return false;
                vistas.push(chave);
                return true;
            });
        },
        // Nenhuma tag escolhida: abre o campo e mostra o aviso nativo
        exigir: function () {
            botao.click();
            campo.required = true;
            campo.reportValidity();
            campo.required = false;
        }
    };
}
