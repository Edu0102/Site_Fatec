# Backend (Flask)

1. `py -3.13 -m venv .venv` and activate it (`.venv\Scripts\activate`)
2. `pip install -r requirements.txt`
3. Create `.env` with `SECRET_KEY=<random text>` (e.g. `python -c "import secrets;print(secrets.token_hex(32))"`)
4. `python seed.py` creates test logins (dev only, never on the real server; `python seed.py --admin EMAIL NAME` creates a real admin; then `python seed.py --tutorial` adds the "Como usar o portal" POP for every active department), then `python app.py` starts the server on http://127.0.0.1:5000 (creates `database.db` from `schema.sql`)
5. `python -m pytest` runs the tests (a few minutes: password hashing is slow on purpose)

Starting the app upgrades an older `database.db` in place (`db.py`): it adds new columns and tables, and rebuilds `PhoneNumber` as contacts while keeping ids and POP links. Back up the file before the first start on a new version.

## Servidor e executável

- `FLASK_DEBUG=1` no `.env` liga o depurador do Flask em `python app.py`. Não use em servidor: o depurador executa código pelo navegador.
- `FRCONT_DB=<caminho>` aponta para outro banco de dados; os arquivos dos POPs vão para `uploads\` na mesma pasta desse banco. Os testes e `demo_data.py` usam isso.
- `requirements-build.txt` = `requirements.txt` + `pyinstaller`; só para gerar o executável.
- `python servidor.py` (ou `FRCont.exe` já gerado) sobe o portal com waitress em `0.0.0.0`, na porta `PORTA` do `.env` (padrão 80). Subcomandos:
  - `criar-admin`: pede e-mail, nome e senha (sem eco) e cria um administrador. Padrões: `admin@test.com` / `Administrador` / `Senha123` (Enter aceita).
  - `redefinir-senha EMAIL`: pede uma senha nova para a conta (para quem perdeu a senha do único admin).
  - `tutorial`: cria o POP "Como usar o portal".
  - `backup [PASTA]`: copia o banco (com o portal rodando) e `Pop/` para `backups/AAAA-MM-DD_HHMM`.
- `demo_data.py CAMINHO_DO_BANCO`: cria um banco novo com dados fictícios para as capturas dos manuais. Só desenvolvimento; não entra no executável.
- Gerar o executável e instalar no servidor: ver a seção "Instalar no servidor" do [README da raiz](../README.md).
