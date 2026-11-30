# Handoff: F.R.Cont WorkFlow (atualizado 2026-11-29)

Ponto de partida para a próxima sessão. Planos em `docs/superpowers/plans/` (só locais: fora do git desde 2026-11-27).

## Sistema em 4 linhas
- Flask (`backend/app.py`) serve as páginas de `wwwroot/` e a API `/api/...`; SQLite em `backend/database.db`; arquivos dos POPs em `backend/uploads/` (fora do git).
- Padrão do backend: `routes/` valida (erros em inglês), `repositories/` faz o SQL, `tests/` em pytest (265 testes, suíte completa ≈ 6-11 min, hash de senha é lento de propósito).
- Front: um script por página; `api.js` faz as chamadas; `header.js` expõe `window.usuario` e marca `data-papel` (itens `[data-so-admin]` só para admin); `tour.js` em todas as páginas.
- Rodar local: `.env` com `SECRET_KEY`, `python seed.py` (usuários de teste, senha `mypassword123`), `python app.py` → http://127.0.0.1:5000. Servidor real (rodando do código): `seed.py --admin EMAIL NOME` e depois `seed.py --tutorial`; no servidor instalado, `FRCont.exe criar-admin` e `FRCont.exe tutorial`.

## Estado
| Plano | Situação |
|---|---|
| 1, 2, 3, 3.5 | ✅ commitados (último: `c94d757`) |
| 4 POPs (arquivo no servidor, links/contatos/itens, departamentos com ícone) | ✅ feito, testado no navegador, revisado; **não commitado** |
| 5 Checklist (tarefas pessoais + checklists de POP) | ✅ idem |
| 6 Tutorial (tour guiado + POP "Como usar o portal") | ✅ idem |
| Instalação no servidor (FRCont.exe via PyInstaller + waitress, `instalar.ps1`/`desinstalar.ps1`, tarefa ao ligar o PC, backup, comandos `servidor.py`) e 3 manuais em PDF (`docs/manuais/`) | ✅ feito e testado: Eduardo rodou a instalação real em `C:\FRCONT TESTE` (instalar, atualizar, reinício automático, desinstalar); **não commitado** |
| Diagramas (contexto, fluxo de dados, MER) | ✅ novo `.drawio` gerado do código, enviado ao Drive como arquivo novo ao lado do original; gerador em `plans/diagramas/gerar_diagramas.py` |

Primeiro passo da próxima sessão: perguntar ao Eduardo o que ele achou do teste local.

## Decisões já tomadas (não perguntar de novo)
- Ferramentas: qualquer um cria; só criador ou admin edita/exclui. "Recentes" por usuário.
- Login com título "F.R.Cont WorkFlow"; "funcionário" → "colaborador" em todo texto visível.
- Colaboradores: sem telefone; colaborador comum só vê os próprios departamentos e colegas; "Excluir" = desativar.
- Datas = dias de São Paulo (UTC-3 fixo); data final inclusiva; datas passadas recusadas. Um acesso por departamento por vez.
- Links/contatos: todos leem; só admin escreve e gerencia filtros; filtros separados por página.
- POPs: arquivo no servidor (20 MB, PDF/Office/texto/imagem), só admin cria/edita/arquiva, POP nunca é apagado (só arquivado), um departamento por POP na tela, "Excluir departamento" = desativar, código de departamento opcional, filtros de categoria removidos (só Todos/Arquivados).
- Checklist: pessoais à esquerda, de POP à direita (título = POP + texto); itens do POP que não mudam (ou só têm o texto corrigido na mesma posição) mantêm o id, então as marcações dos checklists abertos ficam.
- Tutorial: tour por página no item "Tutorial" do menu; abre sozinho uma vez no Hub; POP "Como usar o portal" compartilhado com todos os departamentos ativos na hora do seed.
- Diagramas seguem o sistema real (sem Google Calendar, triagem ou feedback anônimo).
- Front team saiu: a UI é nossa, mantendo o visual de `paginas.css`.

## Pendências e decisões em aberto
- Instalação no servidor, pendente: (1) Eduardo revisar e commitar (nada foi commitado); (2) instalação real no PC do escritório (`build.ps1` -> copiar `dist\FRCont WorkFlow` -> `instalar.ps1` como administrador); (3) trocar a senha do admin inicial (`admin@test.com` / `Senha123`) depois da demonstração; (4) reservar o IP do servidor no roteador e conferir que a rede está como Privada.
- Os PDFs dos manuais não vão para o git (`docs/manuais/pdf/` está no `.gitignore`); gerar com `docs/manuais/gerar-pdfs.ps1`.
- Feito em 2026-11-27: botão "Tornar administrador / Tornar colaborador" na ficha (com confirmação; some na própria ficha e em inativos); `tests/test_hardening.py` (papéis, cookie adulterado/forjado, campos extras ignorados, SQL injection, tipos errados, formulários cross-site) e cabeçalhos de segurança em todas as respostas (nosniff, DENY, same-origin, no-store na API).
- Feito: limite de tentativas de login (5 falhas por e-mail e IP, bloqueio de 15 min; `routes/auth.py`).
- Ainda não feito (pedir antes): HTTPS + `SESSION_COOKIE_SECURE` e Content-Security-Policy (exige tirar os `onclick` inline do `centrallink.html`). Tudo isso é da fase de hospedagem.
- Diagramas: pequenas sobreposições de rótulos no fluxo de dados e duas linhas do MER passando atrás de cabeçalhos; ajustar à mão no draw.io se quiser.
- Artefatos (Data Map, Aula do Backend) ainda descrevem o estado do plano 3; atualizar se o Eduardo pedir.
- Minors aceitos: renomear o POP do tutorial e rodar `--tutorial` de novo cria outro; página Colaboradores só escondida (APIs protegidas); contagens incluem acessos agendados.

## Como trabalhar com o Eduardo
- Nunca commitar/push; ele revisa e commita (este arquivo e os planos ficam fora dos commits).
- Subagentes sempre com `model: "haiku"`.
- Depois de mexer no código: relatório simplificado do que foi feito e por quê.
- Perguntas de decisão em múltipla escolha.
- Testes no navegador: Chrome direto pelo DevTools Protocol (driver em Node puro, sem npm), banco temporário, nunca `database.db`.
