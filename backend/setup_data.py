"""Configuração do primeiro admin, redefinição de senha e o POP do tutorial. Usado pela CLI do servidor (FRCont.exe) e pelo seed.py."""
from db import get_db
from repositories import users, utc_now
from security import hash_password

TUTORIAL_TITLE = "Como usar o portal"
TUTORIAL_CHECKS = [
    "Faça o tour: menu Tutorial, em qualquer página",
    "Abra a Central de POPs e encontre os POPs do seu departamento",
    "Inicie um checklist a partir de um POP",
    "Procure um link na Central de Links usando um filtro",
    "Ache um contato na Lista telefônica",
    "Envie um feedback com uma sugestão",
]


def create_admin(app, email, name, password):
    """Cria um admin ativo; False se o e-mail já estiver cadastrado."""
    with app.app_context():
        email = email.strip().lower()
        if not users.add(name.strip(), email, hash_password(password)):
            return False
        db = get_db()
        db.execute('UPDATE "User" SET user_role = \'admin\' WHERE user_email = ?', (email,))
        db.commit()
        return True


def reset_password(app, email, password):
    """Define uma nova senha e encerra as sessões abertas da conta; False se o e-mail não estiver cadastrado."""
    with app.app_context():
        user = users.get_by_email(email.strip().lower())
        if user is None:
            return False
        return users.update(user["user_id"], None, None, hash_password(password), True)


def seed_tutorial(app):
    """Cria o POP do tutorial publicado, com seu checklist, compartilhado com todos os departamentos ativos.
    False se ele já existir ou se não houver um admin para ser o autor."""
    with app.app_context():
        db = get_db()
        if db.execute('SELECT 1 FROM "Pop" WHERE pop_title = ?', (TUTORIAL_TITLE,)).fetchone():
            return False
        admin = db.execute('SELECT MIN(user_id) FROM "User" WHERE user_role = \'admin\' AND is_active = 1').fetchone()[0]
        if admin is None:
            return False
        now = utc_now()
        pop = db.execute(
            'INSERT INTO "Pop" (created_by, updated_by, pop_title, pop_description, pop_category, pop_status, created_at_utc, '
            'updated_at_utc) VALUES (?, ?, ?, ?, \'Manual\', \'published\', ?, ?)',
            (admin, admin, TUTORIAL_TITLE, "Primeiros passos no F.R.Cont WorkFlow. Siga o checklist para conhecer cada área.",
             now, now)).lastrowid
        for order, text in enumerate(TUTORIAL_CHECKS, 1):
            db.execute('INSERT INTO "StandardCheck" (pop_id, check_text, check_order) VALUES (?, ?, ?)', (pop, text, order))
        db.execute('INSERT INTO "PopDepartment" (pop_id, department_id) SELECT ?, department_id FROM "Department" '
                   'WHERE is_active = 1', (pop,))
        db.commit()
        return True
