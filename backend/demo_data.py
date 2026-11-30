"""Dados de demonstração fictícios para as capturas de tela do manual (só desenvolvimento; não entra no exe).

python demo_data.py CAMINHO_DO_BANCO  -> cria um banco NOVO nesse caminho (recusa se o arquivo já existir)
"""
import os
import sys

from app import create_app
from repositories import (checklists, departments, feedback, links, phones, pop_departments, pop_links, pop_phones, pops,
                          standard_checks, tools, user_departments, users)
from security import hash_password
from setup_data import create_admin, seed_tutorial

ADMIN_EMAIL = "admin@demo.com"
DEMO_PASSWORD = "Demo12345"

DEPARTMENTS = [  # nome, código, ícone (valores oferecidos pelo formulário de departamento em centralpop.html)
    ("Fiscal", "FIS", "bi-receipt"),
    ("Pessoal", "PES", "bi-people"),
    ("Contábil", "CON", "bi-journal-text"),
]

COLLABORATORS = [  # nome, e-mail, departamentos (nome, tipo de acesso)
    ("Rafael Souza", "rafael.souza@demo.com", ["Fiscal"]),
    ("Beatriz Lima", "beatriz.lima@demo.com", ["Pessoal", "Contábil"]),
    ("Lucas Ferreira", "lucas.ferreira@demo.com", ["Fiscal", "Contábil"]),
]

# título, descrição, versão, categoria, departamento, verificações, títulos dos links, nomes dos contatos
POPS = [
    ("Apuração do Simples Nacional", "Apuração mensal do DAS no PGDAS-D, com conferência da receita bruta.", "2.1", "POP",
     "Fiscal",
     ["Conferir as notas fiscais de saída do mês", "Importar o faturamento no PGDAS-D",
      "Conferir a receita bruta acumulada dos últimos 12 meses", "Gerar o DAS e conferir o valor com a apuração",
      "Pagar o DAS até o dia 20 e arquivar o comprovante"],
     ["Portal do Simples Nacional", "Receita Federal"], ["Juliana Prado"]),
    ("Fechamento mensal da folha de pagamento", "Passo a passo do fechamento da folha, do lançamento de eventos à transmissão ao eSocial.",
     "3.0", "POP", "Pessoal",
     ["Conferir admissões, demissões e afastamentos do mês", "Lançar horas extras, faltas e adicionais no sistema de folha",
      "Rodar o cálculo e conferir os totais com o mês anterior", "Emitir os holerites e enviar aos colaboradores",
      "Transmitir os eventos do mês no eSocial e guardar o relatório de fechamento"],
     ["eSocial", "Caixa FGTS"], ["Carlos Mendes", "Renata Gomes"]),
    ("Conciliação bancária", "Conciliação diária dos extratos com o razão, com registro das diferenças encontradas.",
     "1.4", "Protocolo", "Contábil",
     ["Baixar o extrato do banco em OFX ou CSV", "Importar o extrato no sistema contábil",
      "Conciliar os lançamentos com o razão, um a um", "Registrar a justificativa de cada diferença",
      "Enviar o relatório de conciliação para aprovação do gestor"],
     ["Receita Federal"], ["Renata Gomes"]),
    ("Admissão de funcionário", "Rotina de admissão: documentos, registro no eSocial e entrega do contrato.",
     "2.0", "POP", "Pessoal",
     ["Coletar RG, CPF, CTPS, PIS e comprovante de residência", "Registrar o funcionário na folha e no eSocial (evento S-2200)",
      "Solicitar o exame admissional e entregar o ASO ao RH", "Cadastrar vale-transporte e plano de saúde",
      "Entregar o contrato assinado e arquivar a pasta digital"],
     ["eSocial", "Caixa FGTS"], ["Carlos Mendes"]),
]

LINKS = [  # título, descrição, url, assunto, tags
    ("Receita Federal", "Portal da Receita Federal do Brasil.", "https://www.gov.br/receitafederal/pt-br",
     "Tributos federais", ["Federal"]),
    ("Portal do Simples Nacional", "Apuração e consulta do Simples Nacional.",
     "https://www8.receita.fazenda.gov.br/SimplesNacional/", "Simples Nacional", ["Federal"]),
    ("eSocial", "Portal do eSocial: eventos trabalhistas e previdenciários.", "https://www.gov.br/esocial/pt-br",
     "Obrigações trabalhistas", ["Federal", "Trabalhista"]),
    ("SEFAZ-SP", "Portal da Secretaria da Fazenda de São Paulo.", "https://portal.fazenda.sp.gov.br/",
     "ICMS e NF-e", ["Estadual"]),
    ("Caixa FGTS", "Consulta e emissão de documentos do FGTS.", "https://www.caixa.gov.br/",
     "FGTS", ["Federal", "Trabalhista"]),
]

PHONES = [  # nome, departamento, ramal, número de telefone, e-mail, tags
    ("Juliana Prado", "Fiscal", "201", "(11) 90000-0001", "juliana.prado@exemplo.com.br", ["Matriz"]),
    ("Carlos Mendes", "Pessoal", "202", "(11) 90000-0002", "carlos.mendes@exemplo.com.br", ["Matriz"]),
    ("Helpdesk TI", "Contábil", "300", "(11) 90000-0003", "suporte@exemplo.com.br", ["Suporte"]),
    ("Ana Paula Nunes", "Contábil", "", "(11) 90000-0004", "ana.nunes@fornecedor-exemplo.com.br", ["Fornecedor", "Suporte"]),
    ("Marcos Vieira", "Fiscal", "", "(11) 90000-0005", "marcos.vieira@fornecedor-exemplo.com.br", ["Fornecedor"]),
    ("Renata Gomes", "Contábil", "203", "(11) 90000-0006", "renata.gomes@exemplo.com.br", ["Matriz"]),
]

TOOLS = [  # nome, descrição, url, categoria, ícone
    ("Portal gov.br", "Entrada única para os serviços do governo federal.", "https://www.gov.br", "Sites úteis", "bi-globe2"),
    ("Consulta de CNPJ", "Consulta o cadastro de um CNPJ na Receita Federal.",
     "https://solucoes.receita.fazenda.gov.br/servicos/cnpjreva/cnpjreva_solicitacao.asp", "Sites úteis", "bi-search"),
    ("Calculadora do Cidadão", "Correção de valores pela taxa do Banco Central.",
     "https://www3.bcb.gov.br/CALCIDADAO/publico/exibirFormCorrecaoValores.do?method=exibirFormCorrecaoValores",
     "Calculadoras", "bi-calculator"),
    ("Portal da NF-e", "Informações sobre a Nota Fiscal Eletrônica.", "https://www.nfe.fazenda.gov.br/portal/",
     "Sites úteis", "bi-file-earmark-text"),
]


def build(app):
    """Preenche o novo banco com o conteúdo de demonstração e depois com o POP do tutorial."""
    create_admin(app, ADMIN_EMAIL, "Mariana Costa", DEMO_PASSWORD)  # contexto de app próprio, então roda antes do nosso
    with app.app_context():
        admin = users.get_by_email(ADMIN_EMAIL)["user_id"]
        for name, code, icon in DEPARTMENTS:
            departments.add(admin, name, code, icon)
        dept = {d["name"]: d["id"] for d in departments.get_all()}

        for name, email, depts in COLLABORATORS:
            user_id = users.add(name, email, hash_password(DEMO_PASSWORD))
            for dept_name in depts:
                user_departments.assign(user_id, dept[dept_name], "member")
        rafael = users.get_by_email("rafael.souza@demo.com")["user_id"]

        link_ids = {title: links.add(title, description, url, subject, tag_names)
                    for title, description, url, subject, tag_names in LINKS}
        phone_ids = {name: phones.add(name, dept[dept_name], ext, number, email, tag_names)
                     for name, dept_name, ext, number, email, tag_names in PHONES}

        pop_ids = {}
        for title, description, version, category, dept_name, checks, link_titles, contacts in POPS:
            pop = pops.add(admin, title, description, version, category, "published")
            pop_ids[title] = pop
            pop_departments.assign(pop, dept[dept_name], "read")
            for order, text in enumerate(checks, 1):
                standard_checks.add(admin, pop, text, order)
            for link_title in link_titles:
                pop_links.assign(pop, link_ids[link_title])
            for contact in contacts:
                pop_phones.add(pop, phone_ids[contact])

        simples = pop_ids["Apuração do Simples Nacional"]
        checklist = checklists.create(simples, rafael, "Apuração de outubro/2026")
        for item in standard_checks.list_for_pop(simples)[:2]:
            checklists.set_item(rafael, checklist, item["id"], True)

        feedback.add(rafael, pop_ids["Fechamento mensal da folha de pagamento"],
                     "Seria útil incluir no POP o prazo de transmissão de cada evento do eSocial.")

        for name, description, url, category, icon in TOOLS:
            tools.add(admin, name, description, url, category, icon)
    seed_tutorial(app)


def main(argv):
    """Cria o banco de demonstração em argv[1]; 0 em caso de sucesso, 1 se o arquivo já existir."""
    if len(argv) != 2:
        print("Uso: python demo_data.py CAMINHO_DO_BANCO")
        return 2
    path = os.path.abspath(argv[1])
    if os.path.exists(path):
        print(f"Já existe um arquivo em {path}. Escolha outro caminho: o banco de demonstração é sempre criado do zero.")
        return 1
    os.makedirs(os.path.dirname(path), exist_ok=True)
    os.environ["FRCONT_DB"] = path
    os.environ.setdefault("SECRET_KEY", "demo-only-not-secret")  # descartável: este banco tem apenas dados de demonstração
    build(create_app())
    print(f"Banco de demonstração criado em {path}. Admin: {ADMIN_EMAIL} / senha {DEMO_PASSWORD}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
