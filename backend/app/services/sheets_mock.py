"""Mock do Google Sheets para testes local sem credenciais reais."""

from datetime import UTC, datetime, timedelta


async def read_kanban_rows_mock() -> list[list[str]]:
    """Retorna dados fictícios para testes locais."""
    now = datetime.now(UTC)
    return [
        [
            "codCard",
            "type",
            "createdAt",
            "owner",
            "email",
            "deadline",
            "finished",
            "doneDate",
            "executionTime",
        ],
        [
            "CARD-001",
            "feature",
            (now - timedelta(days=5)).strftime("%Y-%m-%d"),
            "Ana Silva",
            "ana@local.dev",
            "",
            "TRUE",
            (now - timedelta(days=1)).strftime("%Y-%m-%d"),
            "2.5",
        ],
        [
            "CARD-002",
            "bug",
            (now - timedelta(days=3)).strftime("%Y-%m-%d"),
            "Ana Silva",
            "ana@local.dev",
            "",
            "FALSE",
            "",
            "0",
        ],
        [
            "CARD-003",
            "feature",
            (now - timedelta(days=7)).strftime("%Y-%m-%d"),
            "Bob Santos",
            "bob@local.dev",
            "",
            "TRUE",
            (now - timedelta(days=2)).strftime("%Y-%m-%d"),
            "3.0",
        ],
        [
            "CARD-004",
            "blocked",
            (now - timedelta(days=4)).strftime("%Y-%m-%d"),
            "Bob Santos",
            "bob@local.dev",
            "",
            "FALSE",
            "",
            "0",
        ],
    ]
