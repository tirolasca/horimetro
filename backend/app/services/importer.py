"""Importação de CSV (aceita ',' ou ';', datas ISO ou dd/mm/aaaa, decimal com vírgula)."""
import csv
import io
from dataclasses import dataclass, field
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import settings
from ..models import DisciplineBudget, Person, Project, TimeEntry

BUDGET_COLUMNS = ["projeto", "inicio", "fim", "disciplina", "horas_orcadas"]
ENTRY_COLUMNS = ["projeto", "disciplina", "pessoa", "data", "horas"]


@dataclass
class ImportResult:
    imported: int = 0
    errors: list[str] = field(default_factory=list)


class CsvFormatError(ValueError):
    pass


def _parse_date(value: str) -> date:
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"data inválida: '{value}'")


def _parse_hours(value: str, max_hours: float | None = None) -> float:
    try:
        hours = float(value.strip().replace(",", "."))
    except ValueError:
        raise ValueError(f"horas inválidas: '{value}'") from None
    if hours <= 0:
        raise ValueError(f"horas devem ser maiores que zero: '{value}'")
    if max_hours is not None and hours > max_hours:
        raise ValueError(f"horas acima do limite de {max_hours:g} h por lançamento: '{value}'")
    return hours


def _rows(content: bytes, required: list[str]) -> list[dict[str, str]]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise CsvFormatError("arquivo deve estar em UTF-8") from None

    first_line = text.splitlines()[0] if text.strip() else ""
    delimiter = ";" if first_line.count(";") > first_line.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)

    header = [h.strip().lower() for h in (reader.fieldnames or [])]
    missing = [c for c in required if c not in header]
    if missing:
        raise CsvFormatError(f"colunas ausentes: {', '.join(missing)}")

    return [{(k or "").strip().lower(): (v or "").strip() for k, v in row.items()} for row in reader]


def import_budgets(db: Session, org_id: int, content: bytes) -> ImportResult:
    result = ImportResult()
    for line, row in enumerate(_rows(content, BUDGET_COLUMNS), start=2):
        try:
            name, discipline = row["projeto"], row["disciplina"]
            if not name or not discipline:
                raise ValueError("projeto e disciplina são obrigatórios")
            start, end = _parse_date(row["inicio"]), _parse_date(row["fim"])
            if end < start:
                raise ValueError("data de fim anterior ao início")
            budget_hours = _parse_hours(row["horas_orcadas"])

            project = db.scalar(select(Project).where(Project.org_id == org_id, Project.name == name))
            if project is None:
                project = Project(org_id=org_id, name=name, start_date=start, end_date=end)
                db.add(project)
                db.flush()
            else:
                project.start_date, project.end_date = start, end

            budget = db.scalar(
                select(DisciplineBudget).where(
                    DisciplineBudget.project_id == project.id,
                    DisciplineBudget.discipline == discipline,
                )
            )
            if budget is None:
                db.add(DisciplineBudget(project_id=project.id, discipline=discipline, budget_hours=budget_hours))
            else:
                budget.budget_hours = budget_hours
            result.imported += 1
        except ValueError as exc:
            result.errors.append(f"linha {line}: {exc}")
    db.commit()
    return result


def import_time_entries(db: Session, org_id: int, content: bytes) -> ImportResult:
    """Idempotente: reimportar a mesma (projeto, disciplina, pessoa, data) atualiza as horas."""
    result = ImportResult()
    for line, row in enumerate(_rows(content, ENTRY_COLUMNS), start=2):
        try:
            project = db.scalar(select(Project).where(Project.org_id == org_id, Project.name == row["projeto"]))
            if project is None:
                raise ValueError(f"projeto '{row['projeto']}' não encontrado (importe o orçamento antes)")
            discipline = row["disciplina"]
            if not db.scalar(
                select(DisciplineBudget.id).where(
                    DisciplineBudget.project_id == project.id,
                    DisciplineBudget.discipline == discipline,
                )
            ):
                raise ValueError(f"disciplina '{discipline}' não orçada no projeto '{project.name}'")
            if not row["pessoa"]:
                raise ValueError("pessoa é obrigatória")
            day = _parse_date(row["data"])
            hours = _parse_hours(row["horas"], settings.MAX_HOURS_PER_ENTRY)

            person = db.scalar(select(Person).where(Person.org_id == org_id, Person.name == row["pessoa"]))
            if person is None:
                person = Person(org_id=org_id, name=row["pessoa"])
                db.add(person)
                db.flush()

            entry = db.scalar(
                select(TimeEntry).where(
                    TimeEntry.project_id == project.id,
                    TimeEntry.discipline == discipline,
                    TimeEntry.person_id == person.id,
                    TimeEntry.date == day,
                )
            )
            if entry is None:
                db.add(TimeEntry(project_id=project.id, discipline=discipline, person_id=person.id, date=day, hours=hours))
            else:
                entry.hours = hours
            result.imported += 1
        except ValueError as exc:
            result.errors.append(f"linha {line}: {exc}")
    db.commit()
    return result
