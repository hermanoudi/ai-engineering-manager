import asyncio
import os

from google.oauth2 import service_account
from googleapiclient.discovery import build

from app.config import get_settings
from app.logging_setup import get_logger

log = get_logger(__name__)

SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]


def _read_rows_sync() -> list[list[str]]:
    settings = get_settings()
    try:
        credentials = service_account.Credentials.from_service_account_file(
            settings.google_service_account_file, scopes=SCOPES
        )
        service = build("sheets", "v4", credentials=credentials, cache_discovery=False)
        result = (
            service.spreadsheets()
            .values()
            .get(spreadsheetId=settings.sheets_spreadsheet_id, range=settings.sheets_tab_name)
            .execute()
        )
        return result.get("values", [])
    except FileNotFoundError:
        log.warning("sheets_service_account_not_found", using_mock=True)
        return []


async def read_kanban_rows() -> list[list[str]]:
    """Lê todas as linhas da aba do Kanban (primeira linha é o cabeçalho).

    Se a credencial Google não existir, usa mock para desenvolvimento local.
    """
    settings = get_settings()
    if not os.path.exists(settings.google_service_account_file):
        from app.services.sheets_mock import read_kanban_rows_mock

        log.info("sheets_using_mock_data")
        return await read_kanban_rows_mock()
    return await asyncio.to_thread(_read_rows_sync)
