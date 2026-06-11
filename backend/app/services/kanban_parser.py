import re
from datetime import datetime

from app.logging_setup import get_logger
from app.models import KanbanCard

log = get_logger(__name__)

EXPECTED_COLUMNS = [
    "codCard",
    "type",
    "createdAt",
    "owner",
    "email",
    "deadline",
    "finished",
    "doneDate",
    "executionTime",
]

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_TRUTHY = {"true", "sim", "yes", "1", "x", "finalizado"}
_DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%dT%H:%M:%S", "%d/%m/%Y %H:%M:%S"]


def _parse_date(value: str) -> datetime | None:
    value = value.strip()
    if not value:
        return None
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    log.warning("kanban_parser_invalid_date", value=value)
    return None


def _parse_execution_time(value: str, cod_card: str) -> float:
    value = value.strip().replace(",", ".")
    if not value:
        return 0.0
    try:
        return float(value)
    except ValueError:
        log.warning("kanban_parser_invalid_execution_time", cod_card=cod_card, value=value)
        return 0.0


def _is_valid_email(value: str) -> bool:
    return bool(_EMAIL_RE.match(value.strip()))


def parse_rows(rows: list[list[str]]) -> list[KanbanCard]:
    """Parseia as linhas da planilha (primeira linha = cabeçalho).

    Regras do PRD:
    - linha inteira vazia é ignorada (a API do Sheets já omite as linhas
      vazias do final, então não há risco de varrer o grid inteiro);
    - executionTime inválido vira 0 com warning;
    - e-mail inválido/ausente mantém o card só nas métricas macro (email vazio);
    - card só é considerado finalizado quando `finished` tem valor truthy
      (ex.: "FINALIZADO", "TRUE") E `doneDate` está preenchida com data válida.
    """
    if not rows:
        return []

    header = [h.strip() for h in rows[0]]
    col_index = {name: header.index(name) for name in EXPECTED_COLUMNS if name in header}

    def cell(row: list[str], column: str) -> str:
        idx = col_index.get(column)
        if idx is None or idx >= len(row):
            return ""
        return str(row[idx]).strip()

    cards: list[KanbanCard] = []
    for row in rows[1:]:
        if not any(str(value).strip() for value in row):
            continue

        cod_card = cell(row, "codCard")
        if not cod_card:
            log.warning("kanban_parser_row_without_codcard", row=row)
            continue

        email = cell(row, "email").lower()
        if email and not _is_valid_email(email):
            log.warning("kanban_parser_invalid_email", cod_card=cod_card, email=email)
            email = ""

        done_date = _parse_date(cell(row, "doneDate"))
        finished = cell(row, "finished").lower() in _TRUTHY and done_date is not None
        if cell(row, "finished").lower() in _TRUTHY and done_date is None:
            log.warning("kanban_parser_finished_sem_done_date", cod_card=cod_card)

        cards.append(
            KanbanCard(
                cod_card=cod_card,
                type=cell(row, "type"),
                created_at=_parse_date(cell(row, "createdAt")),
                owner=cell(row, "owner"),
                email=email,
                deadline=_parse_date(cell(row, "deadline")),
                finished=finished,
                done_date=done_date,
                execution_time=_parse_execution_time(cell(row, "executionTime"), cod_card),
            )
        )
    return cards
