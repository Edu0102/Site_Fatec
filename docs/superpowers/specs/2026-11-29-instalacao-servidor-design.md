# Instalação no servidor do escritório — design

Data: 2026-11-29 · Autor: Eduardo (com Claude) · **Aprovado em 2026-11-29**

## Intenção

Levar o F.R.Cont WorkFlow do computador de desenvolvimento para um PC dedicado do escritório, para a equipe usar
no dia a dia pela rede local. Eduardo instala pessoalmente, mas precisa **apresentar o plano** à contadora dona do
escritório e deixar documentação para quem mantém e para quem usa.

## Objetivos

1. Um `FRCont.exe` que roda o portal sem precisar instalar Python no servidor.
2. O portal sobe **sozinho quando o Windows liga, sem ninguém fazer login**, e volta sozinho se cair.
3. Os dados ficam numa pasta fixa, separados do programa: atualizar o programa nunca toca nos dados.
4. Uma instalação de um comando (`instalar.ps1`), que também serve para atualizar.
5. Três PDFs:
   - **Técnico** (Eduardo / quem der manutenção): instalar, atualizar, backup e restauração, problemas comuns.
   - **Demonstração** (contadora dona do escritório): como o sistema funciona, onde ficam os dados, segurança,
     backup, em linguagem simples; fica com ela e tem **assinatura do Eduardo**.
   - **Equipe** (colaboradores): como acessar e usar no dia a dia, FAQ e como podem ajudar (feedback, avisar
     problemas).

## Fora do escopo

- Acesso pela internet, de casa ou celular fora do escritório (só a rede local).
- HTTPS / certificado (rede local, decisão consciente; registrado no PDF Técnico).
- Instalador gráfico ("Avançar > Avançar").
- Backup automático agendado (o backup é um comando; agendar fica como melhoria futura no PDF Técnico).

## Anti-objetivos (seria fracasso mesmo funcionando)

- Perder o banco ou os POPs numa atualização ou reinício.
- Precisar alguém fazer login no PC para o portal funcionar.
- Deixar o portal visível fora da rede do escritório.
- PDF da dona cheio de termos técnicos.

## Restrições

- Servidor: PC Windows dedicado, sempre ligado, geralmente sem ninguém logado.
- Backend atual: Flask + SQLite (`backend/`), páginas em `wwwroot/`, servidas pelo próprio Flask.
- Hoje `database.db`, `uploads/` e `schema.sql` são procurados na pasta do código (`app.root_path`) e o
  `wwwroot` em `backend/../wwwroot`. Num executável isso precisa mudar (ver "Caminhos").
- A senha usa PBKDF2 com 600 mil iterações (~0,3 s por login); ok para o volume do escritório.
- Nada de commit/push sem o Eduardo revisar.

## Abordagens consideradas

**Rodar sem login**
- **A. Agendador de Tarefas, "ao iniciar o sistema", conta SYSTEM, reiniciar em falha — escolhida.** Nativo do
  Windows, nada a instalar, dá para ver/parar no próprio Agendador. Não aparece em "Serviços".
- B. Serviço do Windows via NSSM — aparece em "Serviços", mas exige binário de terceiros sem manutenção.
- C. Pasta Inicializar — descartada: só roda após login.

**Empacotamento:** PyInstaller em modo **pasta** (não arquivo único: o arquivo único extrai para uma pasta temporária
a cada execução). Servidor web de produção: **waitress** (puro Python, roda no Windows) no lugar do servidor de
desenvolvimento do Flask.

**Instalação:** script PowerShell `instalar.ps1` (escolhido) em vez de instalador Inno Setup — quem instala é o
próprio Eduardo, então o assistente gráfico não compensa a ferramenta extra.

**PDFs:** escritos em HTML com a identidade do portal (logo, cores, fontes do `style.css`) e convertidos com o
Microsoft Edge em modo headless (`--print-to-pdf`), que já vem no Windows. Fontes HTML ficam no repositório.

## Estrutura no servidor (decidida com o Eduardo)

```
C:\FRCONT WORKFLOW\
├── database\        database.db (usuários, POPs, links, contatos, fotos dos colaboradores...)
├── Pop\             arquivos enviados nos POPs (nome interno aleatório: pop-<id>-<hex>.<ext>)
├── system\          FRCont.exe + _internal\ (Python, páginas, CSS, JS, logo, schema.sql)
│   ├── .env         SECRET_KEY e PORTA (gerado na instalação; preservado nas atualizações)
│   └── logs\        frcont.log (rotativo)
└── backups\         criada pelo comando de backup
```

- Atualizar = rodar o `instalar.ps1` da versão nova: para a tarefa, substitui `system\` **preservando `.env` e
  `logs\`**, inicia a tarefa. `database\` e `Pop\` nunca são tocadas.
- Backup = `database\` + `Pop\` (ver "Backup").

## O executável (`FRCont.exe`)

Ponto de entrada novo, `backend/servidor.py` (nome é chamada do construtor), com subcomandos:

| Comando | O que faz |
|---|---|
| `FRCont.exe` | sobe o portal com waitress em `0.0.0.0:<PORTA>` (padrão 80) |
| `FRCont.exe criar-admin` | pede nome, e-mail e senha (sem eco) e cria um admin — reaproveita `seed.create_admin` |
| `FRCont.exe redefinir-senha EMAIL` | pede uma senha nova (sem eco) para a conta; saída para "esqueci a senha do único admin" *(decisão do Claude, após revisão)* |
| `FRCont.exe tutorial` | cria o POP "Como usar o portal" — reaproveita `seed.seed_tutorial` |
| `FRCont.exe backup [pasta]` | backup seguro com o portal rodando (ver "Backup") |

- `python app.py` continua igual para desenvolvimento.
- `seed.py` de desenvolvimento (usuários de teste) **não** é empacotado. `create_admin` e `seed_tutorial` saem do
  `seed.py` para um módulo que entra no pacote (o `seed.py` passa a importá-los).

### Caminhos

`create_app` passa a aceitar a base de dados/arquivos por configuração:
- Rodando empacotado (`sys.frozen`): raiz = pasta acima da pasta do exe (`C:\FRCONT WORKFLOW`);
  `DATABASE = raiz\database\database.db`, `UPLOAD_FOLDER = raiz\Pop`, `.env` em `system\`;
  `wwwroot` e `schema.sql` lidos de dentro do pacote (`sys._MEIPASS`).
- Rodando do código: tudo como hoje.
- As pastas `database\` e `Pop\` são criadas se não existirem.

### Rede

- Escuta em todas as interfaces na porta do `.env` (`PORTA`, padrão 80). Se 80 estiver ocupada, o instalador avisa e
  usa 8080.
- Regra de Firewall "FRCont WorkFlow": entrada TCP na porta, **somente perfil Privado** (rede local).
- Endereço para a equipe: `http://<NOME-DO-PC>` (ou `:8080`). A rede do escritório precisa estar marcada como
  "Privada" no Windows; o PDF Técnico explica como conferir.
- O cookie de sessão segue sem `Secure` (HTTP na rede local) — registrado no PDF Técnico.

### Logs

`system\logs\frcont.log`, rotativo (5 arquivos de 1 MB), com início/parada e erros. Sem dados pessoais além do que o
waitress já registra.

## Início automático

Tarefa agendada "FRCont WorkFlow", criada pelo `instalar.ps1`:
- Gatilho: ao iniciar o sistema (com atraso de ~30 s para a rede subir).
- Conta: SYSTEM; executar com privilégios mais altos; não parar por tempo de execução.
- Se falhar: reiniciar a cada 1 min, até 999 vezes.
- Executar mesmo na bateria (caso seja notebook).

## `instalar.ps1`

Roda uma vez, como administrador, a partir da pasta da versão gerada (`dist\`). Passos:
1. Confere se está como administrador.
2. Cria `C:\FRCONT WORKFLOW\{database,Pop,system,backups}`.
3. Se a tarefa existir (é atualização): roda `FRCont.exe backup` antes de tudo *(decisão do Claude)* e para a tarefa.
4. Copia `FRCont.exe` + `_internal\` para `system\` (preserva `.env` e `logs\`).
5. Se não existir `.env`: gera `SECRET_KEY` aleatória (32 bytes) e escolhe a porta (80 ou 8080).
6. Cria/atualiza a regra de Firewall e a tarefa agendada. Se a rede ativa estiver como "Pública", avisa e pergunta
   (S/N) antes de mudar para "Privada" *(decisão do Claude)*.
7. Na primeira instalação: cria o admin inicial e roda `FRCont.exe tutorial`. **Decisão do Eduardo:** o servidor
   começa vazio, só com o admin `admin@test.com` / `Senha123` (nome "Administrador"), porque na demonstração ele
   cria a conta da dona pela tela. O instalador mostra esses valores como padrão (Enter aceita) e avisa para trocar
   a senha depois da demonstração. Nenhuma outra conta, departamento ou POP de teste vai para o servidor.
8. Inicia a tarefa, espera o portal responder e mostra o endereço para a equipe **pelo nome do PC e pelo IP**
   *(decisão do Claude: nem toda rede resolve o nome)*. O IP do servidor **já está reservado** no roteador
   (Eduardo); o PDF Técnico registra isso e explica como conferir.

Também um `desinstalar.ps1` que remove tarefa e regra de Firewall e **não apaga** `database\`, `Pop\` nem
`backups\`.

## Backup

`FRCont.exe backup` gera `backups\AAAA-MM-DD_HHMM\` com:
- `database.db` copiado pela API de backup do SQLite (seguro com o portal rodando);
- cópia de `Pop\`.

O PDF Técnico explica: rodar o backup, copiar `backups\` para um pendrive/nuvem, e restaurar (parar a tarefa, trocar
`database\` e `Pop\`, iniciar). Agendar o backup no Agendador fica descrito como passo opcional.

## Build (no PC de desenvolvimento)

- `backend/requirements.txt` ganha `waitress`; `pyinstaller` vai num `requirements-build.txt` (só para gerar).
- `build.ps1` na raiz: roda os testes, roda o PyInstaller (spec versionado), monta `dist\FRCont WorkFlow\` com
  `system\`, `instalar.ps1`, `desinstalar.ps1` e os 3 PDFs.
- Teste de fumaça: subir o exe gerado numa pasta temporária, abrir `/login.html`, logar.

## Os três PDFs

Fontes em `docs/manuais/` (HTML + CSS de impressão A4 com a logo), gerados pelo `build.ps1` com o Edge headless.
Capturas de tela do portal com dados de exemplo (sem dados reais): um script de dados de demonstração (nomes,
departamentos, POPs, links e contatos fictícios) num banco temporário, usado só para as capturas *(decisão do Claude)*.

**1. Técnico — "Manual de instalação e manutenção"**: requisitos do PC; estrutura de pastas; instalar passo a passo;
deixar a rede como Privada; primeiro admin; endereço da equipe; atualizar; backup e restauração; logs; problemas
comuns (porta ocupada, Firewall, rede pública, esqueci a senha do admin, PC reiniciou, portal não abre); decisões de
segurança (só rede local, HTTP, bloqueio de login após 5 erros — zera se o portal reiniciar —, senha com hash);
**trocar a senha do admin inicial depois da demonstração**; seção própria "Esqueci a senha do admin" com o passo a
passo do `FRCont.exe redefinir-senha EMAIL` (pedido do Eduardo).

**2. Demonstração — "Apresentação do F.R.Cont WorkFlow"** (para a dona do escritório): o que é e para que serve;
o que cada área faz (com capturas); quem pode o quê (admin x colaborador); onde ficam os dados e quem tem acesso;
backup e o que acontece se o PC desligar; o que o sistema não faz (não acessa de fora). Termina com
"Responsável técnico", nome do Eduardo, data e linha de assinatura.

**3. Equipe — "Guia rápido do F.R.Cont WorkFlow"**: como acessar (endereço, favoritos), primeiro login e trocar
senha, cada área em poucas linhas, tour/tutorial dentro do portal, FAQ (esqueci a senha, não vejo um POP, o portal
não abre, como mandar feedback) e como ajudar (usar o Feedback, avisar problemas, manter POPs atualizados).

## Correções pequenas incluídas

- `seed.py`: texto do tutorial ainda diz "Central de POP's" → "Central de POPs".

## Deixado para o construtor

- Detalhes do spec do PyInstaller (hidden imports, ícone do exe usando a logo).
- Texto exato e capturas dos PDFs, seguindo os tópicos acima.
- Como o `instalar.ps1` detecta porta ocupada.
