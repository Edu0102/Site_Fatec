# F.R.Cont WorkFlow (Site Fatec)

Portal interno da equipe: POPs, checklists, central de links, lista telefônica, ferramentas e colaboradores, com login e dados guardados no servidor.

## Sumário

- [Como rodar](#como-rodar)
- [Instalar no servidor](#instalar-no-servidor)
- [Estrutura do projeto](#estrutura-do-projeto)
- [Páginas e situação](#páginas-e-situação)
- [Permissões](#permissões)
- [Como o front fala com o backend](#como-o-front-fala-com-o-backend)
- [Testes](#testes)
- [Tecnologias](#tecnologias)

## Como rodar

Passo a passo completo em [backend/README.md](backend/README.md). Resumo:

1. Em `backend/`, crie o ambiente virtual e instale `requirements.txt`.
2. Crie `backend/.env` com `SECRET_KEY=<texto aleatório>`.
3. `python seed.py` cria os logins de teste (só em desenvolvimento; senha `mypassword123`):
   - `admin@test.com`: administrador
   - `basic@test.com`: colaborador comum
4. `python app.py` sobe o servidor em http://127.0.0.1:5000.

O Flask serve as páginas de `wwwroot/` e a API em `/api/...`. O banco é SQLite (`backend/database.db`). Ele é criado a partir de `schema.sql` e, ao subir, um banco antigo é atualizado automaticamente (colunas e tabelas novas).

## Instalar no servidor

Para o PC do escritório (Windows, sempre ligado, sem login). O programa vira um `FRCont.exe` que não precisa de Python; os dados ficam em `C:\FRCONT WORKFLOW\database` e `Pop`, separados do programa.

1. No PC de desenvolvimento, em `backend/`, crie `.venv` e instale `requirements-build.txt` (inclui o `requirements.txt`).
2. Na raiz, rode `powershell -NoProfile -ExecutionPolicy Bypass -File build.ps1`. Ele roda os testes, gera o `FRCont.exe` com PyInstaller e monta `dist\FRCont WorkFlow\` (use `-SemTestes` para pular os testes).
3. Copie a pasta `dist\FRCont WorkFlow` para o servidor.
4. No servidor, abra o PowerShell como administrador, entre na pasta copiada e rode:
   ```powershell
   Set-ExecutionPolicy -Scope Process Bypass
   .\instalar.ps1
   ```
   O instalador cria a tarefa que sobe o portal com o Windows e a regra de Firewall. Ele pergunta o administrador inicial, pode pedir para trocar a rede Pública por Privada e faz backup antes de uma atualização. Rodar de novo atualiza o programa sem tocar nos dados.
5. Na primeira instalação, o servidor começa só com o admin `admin@test.com` / `Senha123` (se aceitar os padrões do instalador). **Troque essa senha depois da demonstração.**

Manuais em PDF (vêm na pasta `manuais\` do pacote). Os PDFs não vão para o git: gere-os com `docs/manuais/gerar-pdfs.ps1` (Microsoft Edge), a partir de `docs/manuais/*.html`, e eles saem em `docs/manuais/pdf/`:

- `Manual Técnico.pdf`: instalar, atualizar, backup, problemas comuns.
- `Apresentação F.R.Cont WorkFlow.pdf`: para a responsável do escritório.
- `Guia da Equipe.pdf`: como acessar e usar no dia a dia.

Para remover a tarefa e a regra de Firewall, rode `.\desinstalar.ps1` (os dados não são apagados).

## Estrutura do projeto

```text
Site_Fatec/
├── backend/
│   ├── app.py              # cria o app Flask e registra as rotas (python app.py = desenvolvimento)
│   ├── servidor.py         # ponto de entrada do FRCont.exe (servidor waitress e comandos do servidor)
│   ├── paths.py            # onde ficam banco, POPs e .env (muda no executável)
│   ├── schema.sql          # tabelas do banco
│   ├── db.py               # conexão SQLite e migração de bancos antigos
│   ├── auth.py / security.py  # sessão, papéis (admin/colaborador) e hash de senha
│   ├── routes/             # validação de entrada e respostas HTTP (erros em inglês)
│   ├── repositories/       # SQL
│   ├── tests/              # pytest
│   ├── seed.py             # logins de teste (dev), importa setup_data
│   ├── setup_data.py       # primeiro admin, redefinir senha, POP do tutorial (usado também pelo exe)
│   ├── demo_data.py        # dados fictícios para as capturas dos manuais (dev)
│   ├── requirements-build.txt / FRCont.spec  # gerar o exe (PyInstaller)
│   └── uploads/            # arquivos dos POPs (criada sozinha, fora do git)
├── docs/manuais/           # fontes HTML dos 3 PDFs, manual.css, img/, gerar-pdfs.ps1
├── build.ps1               # testes + PyInstaller + monta dist\FRCont WorkFlow
├── instalar.ps1 / desinstalar.ps1  # instalação no servidor (administrador)
├── wwwroot/
│   ├── index.html          # Hub inicial
│   ├── login.html          # Login "F.R.Cont WorkFlow"
│   ├── html/               # demais páginas
│   ├── css/                # paginas.css, style.css
│   ├── js/                 # <pagina>.js (interface do time de design) + <pagina>-api.js (ligação com o backend)
│   └── assets/             # logo
└── docs/superpowers/       # planos de implementação e HANDOFF.md (estado atual do trabalho)
```

## Páginas e situação

| Página | Arquivos | Situação |
|---|---|---|
| Login | `login.html` | Ligada ao backend (sessão no servidor) |
| Hub inicial | `index.html`, `hub-api.js` | Ligado: nome, departamentos, POPs recentes, checklists abertos, links cadastrados, ferramentas recentes |
| Ferramentas | `ferramentas.html`, `ferramentas-api.js` | Ligada |
| Colaboradores | `colaboradores.html`, `colaboradores-api.js` | Ligada (usuários, departamentos, acessos temporários) |
| Central de Links | `centrallink.html`, `centrallink-api.js` | Ligada: busca, filtros por tag, cadastro pelo admin |
| Lista telefônica | `listatelefonica.html`, `listatelefonica-api.js` | Ligada: contatos com departamento, ramal, telefone, e-mail e tags |
| Feedback | `feedback.html`, `feedback-api.js` | Ligado |
| Central de POPs | `centralpop.html`, `centralpop.js` | Ligada: departamentos, POPs com arquivo (até 20 MB), links, contatos e itens de checklist; colaborador vê só os seus departamentos |
| Checklist | `checklist.html`, `checklist.js` | Ligada: tarefas pessoais à esquerda, checklists de POP à direita |
| Tutorial | `tour.js` (todas as páginas) | Item "Tutorial" do menu abre um tour guiado da página; no Hub abre sozinho na primeira visita. Há também o POP "Como usar o portal" |

## Permissões

- **Todos os logados:** leem links, contatos e ferramentas; criam ferramentas; veem os próprios departamentos e colegas; veem e baixam os POPs publicados dos seus departamentos, fazem checklists e tarefas pessoais.
- **Admin:**
  - cria, edita e exclui links e contatos, e gerencia os filtros (tags) de cada página;
  - gerencia colaboradores e acessos;
  - cria, edita e arquiva POPs (com arquivo, links, contatos e itens de checklist) e cria, edita e desativa departamentos. POPs nunca são apagados, só arquivados.
- **Ferramentas:** só quem criou ou um admin pode editar ou excluir.
- **Na interface:** itens só de admin levam o atributo `data-so-admin` e ficam escondidos para os outros. A proteção de verdade está na API (403).

## Como o front fala com o backend

- `js/api.js` tem a função `api(método, url, corpo)`, que faz todas as chamadas. Erros viram `Error` com a mensagem do backend, e uma resposta 401 leva para o login.
- `js/header.js` expõe `window.usuario` e marca `data-papel` no `<html>`.
- Cada página tem o script do time de design (interface, eventos como `link:salvar`) e um `*-api.js` nosso, que carrega os dados e responde a esses eventos.

## Testes

Em `backend/`: `python -m pytest` (265 testes; a suíte completa leva alguns minutos porque o hash de senha é lento de propósito).

O GitHub roda a mesma suíte sozinho a cada push e pull request (`.github/workflows/tests.yml`); o resultado aparece na aba **Actions** e no PR.

## Tecnologias

- Python 3.13, Flask, SQLite
- HTML5, CSS3, JavaScript sem framework
- Bootstrap Icons via CDN
