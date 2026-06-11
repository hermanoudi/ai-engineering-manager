from app.services.kanban_parser import EXPECTED_COLUMNS, parse_rows

HEADER = list(EXPECTED_COLUMNS)


def _row(
    cod="CARD-1",
    type_="feature",
    created="01/06/2026",
    owner="Dev",
    email="dev@corp.com",
    deadline="15/06/2026",
    finished="TRUE",
    done="08/06/2026",
    exec_time="3.5",
):
    return [cod, type_, created, owner, email, deadline, finished, done, exec_time]


def test_linha_valida():
    cards = parse_rows([HEADER, _row()])
    assert len(cards) == 1
    card = cards[0]
    assert card.cod_card == "CARD-1"
    assert card.email == "dev@corp.com"
    assert card.execution_time == 3.5
    assert card.finished is True
    assert card.created_at is not None


def test_execution_time_invalido_vira_zero():
    cards = parse_rows([HEADER, _row(exec_time="abc")])
    assert cards[0].execution_time == 0.0


def test_execution_time_com_virgula():
    cards = parse_rows([HEADER, _row(exec_time="2,5")])
    assert cards[0].execution_time == 2.5


def test_linha_vazia_e_ignorada():
    rows = [HEADER, _row(cod="CARD-1"), ["", "", "", "", "", "", "", "", ""], _row(cod="CARD-2")]
    cards = parse_rows(rows)
    assert [c.cod_card for c in cards] == ["CARD-1", "CARD-2"]


def test_linha_vazia_entre_cabecalho_e_dados():
    rows = [HEADER, [], _row(cod="CARD-1")]
    cards = parse_rows(rows)
    assert [c.cod_card for c in cards] == ["CARD-1"]


def test_finalizado_com_done_date_marca_finished():
    cards = parse_rows([HEADER, _row(finished="FINALIZADO", done="08/06/2026")])
    assert cards[0].finished is True


def test_finalizado_sem_done_date_continua_ativo():
    cards = parse_rows([HEADER, _row(finished="FINALIZADO", done="")])
    assert cards[0].finished is False


def test_finished_vazio_continua_ativo():
    cards = parse_rows([HEADER, _row(finished="", done="")])
    assert cards[0].finished is False


def test_email_invalido_vira_vazio():
    cards = parse_rows([HEADER, _row(email="nao-eh-email")])
    assert cards[0].email == ""


def test_email_ausente_mantem_card():
    cards = parse_rows([HEADER, _row(email="")])
    assert len(cards) == 1
    assert cards[0].email == ""


def test_planilha_vazia():
    assert parse_rows([]) == []
    assert parse_rows([HEADER]) == []
