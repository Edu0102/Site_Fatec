# docs — manuais do F.R.Cont WorkFlow

Os manuais são escritos em HTML com a identidade visual do portal e convertidos em PDF pelo Microsoft Edge.

| Manual | Fonte | Para quem |
|---|---|---|
| Manual Técnico | `manuais/tecnico.html` | Quem instala e mantém o servidor: instalação, atualização, backup, problemas comuns |
| Apresentação | `manuais/demonstracao.html` | A direção do escritório: o que o sistema faz, onde ficam os dados, segurança |
| Guia da Equipe | `manuais/equipe.html` | Os colaboradores: como acessar e usar no dia a dia, perguntas frequentes |

- `manuais/manual.css`: layout de impressão (A4, capa, rodapé com número de página).
- `manuais/img/`: capturas de tela feitas com dados fictícios.

## Gerar os PDFs

No PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File docs\manuais\gerar-pdfs.ps1
```

Os PDFs saem em `docs/manuais/pdf/`. Essa pasta fica fora do git, porque os PDFs são gerados a partir das fontes.
