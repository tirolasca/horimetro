"""Operações administrativas:  python -m app.cli create-org --name "Empresa" --admin-email a@b.com"""
import argparse
import getpass
import os
import sys

from sqlalchemy import select

from . import settings
from .database import SessionLocal
from .models import Organization, User
from .services import accounts


def _password(args) -> str:
    password = args.password or os.getenv("HORIMETRO_PASSWORD") or getpass.getpass("Senha: ")
    if len(password) < settings.MIN_PASSWORD_LENGTH:
        sys.exit(f"A senha deve ter ao menos {settings.MIN_PASSWORD_LENGTH} caracteres.")
    return password


def create_org(args) -> None:
    with SessionLocal() as db:
        org = accounts.create_organization(db, args.name)
        accounts.create_user(db, org, args.admin_email, args.admin_name, _password(args), "admin")
        db.commit()
        print(f"Organização '{org.name}' criada com administrador {args.admin_email}.")


def create_user(args) -> None:
    with SessionLocal() as db:
        org = db.scalar(select(Organization).where(Organization.name == args.org))
        if org is None:
            sys.exit(f"Organização '{args.org}' não encontrada.")
        accounts.create_user(db, org, args.email, args.name, _password(args), args.role)
        db.commit()
        print(f"Usuário {args.email} ({args.role}) criado em '{org.name}'.")


def list_users(_args) -> None:
    with SessionLocal() as db:
        for u in db.scalars(select(User).order_by(User.org_id, User.email)):
            print(f"{u.org_id}\t{u.email}\t{u.role}\t{'ativo' if u.is_active else 'inativo'}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(required=True)

    p = sub.add_parser("create-org", help="Cria uma organização com seu primeiro administrador")
    p.add_argument("--name", required=True)
    p.add_argument("--admin-email", required=True)
    p.add_argument("--admin-name", default="Administrador")
    p.add_argument("--password", help="Evite: prefira o prompt ou HORIMETRO_PASSWORD")
    p.set_defaults(func=create_org)

    p = sub.add_parser("create-user", help="Cria um usuário em uma organização existente")
    p.add_argument("--org", required=True)
    p.add_argument("--email", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--role", choices=["admin", "manager", "viewer"], default="viewer")
    p.add_argument("--password", help="Evite: prefira o prompt ou HORIMETRO_PASSWORD")
    p.set_defaults(func=create_user)

    sub.add_parser("list-users", help="Lista usuários").set_defaults(func=list_users)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
