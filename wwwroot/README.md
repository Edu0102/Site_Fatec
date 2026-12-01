# wwwroot — telas do portal

Front-end do F.R.Cont WorkFlow em HTML, CSS e JavaScript puro (sem framework). O Flask serve esta pasta na raiz do site e a API em `/api/...`; detalhes no [README principal](../README.md).

## Páginas

| Página | Arquivo | O que faz |
|---|---|---|
| Login | `login.html` | Entrada com e-mail e senha |
| Início (Hub) | `index.html` | Resumo do dia: POPs recentes, checklists em andamento, ferramentas |
| Checklist | `html/checklist.html` | Tarefas pessoais e checklists dos POPs |
| POPs | `html/centralpop.html` | Procedimentos por departamento, com documento anexo e checklist |
| Central de Links | `html/centrallink.html` | Sites úteis com busca e filtros por tag |
| Lista telefônica | `html/listatelefonica.html` | Contatos e ramais |
| Ferramentas | `html/ferramentas.html` | Atalhos para sistemas e calculadoras |
| Colaboradores | `html/colaboradores.html` | Equipe, departamentos e acesso temporário (admin) |
| Feedback | `html/feedback.html` | Sugestões e problemas enviados à administração |

## Scripts (`js/`)

- `<pagina>.js`: só a interface (desenho, filtros, modais).
- `<pagina>-api.js`: a ligação dessa página com o backend.
- Compartilhados:
  - `api.js`: chamadas ao backend, avisos de erro em português e fechamento de modais.
  - `menu.js`: menu lateral e menu do usuário, iguais em todas as páginas.
  - `header.js` e `menu-usuario.js`: nome, foto, tema escuro e troca de senha.
  - `seletor-tags.js`: escolha de tags nos cadastros.
  - `tour.js`: tutorial guiado de cada página.

## Estilos (`css/`)

- `style.css`: base visual (cores, botões, formulários, modais e tema escuro).
- `paginas.css`: o layout de cada página.
