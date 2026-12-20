import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chamados import (
    alterar_status,
    buscar_chamado,
    conectar,
    criar_chamado,
    listar_chamados,
    pesquisar,
    resumo,
)


def banco_temporario(tmp_path):
    return conectar(tmp_path / "teste.db")


def test_criar_e_buscar_chamado(tmp_path):
    conn = banco_temporario(tmp_path)
    chamado_id = criar_chamado(
        conn, "Impressora não imprime", "Fila travada", "Maria", "alta"
    )
    chamado = buscar_chamado(conn, chamado_id)
    assert chamado["titulo"] == "Impressora não imprime"
    assert chamado["status"] == "aberto"
    assert chamado["prioridade"] == "alta"


def test_listar_por_status_e_resolver(tmp_path):
    conn = banco_temporario(tmp_path)
    primeiro = criar_chamado(conn, "Sem internet")
    criar_chamado(conn, "Trocar mouse")
    alterar_status(conn, primeiro, "resolvido", "Reiniciado o roteador")

    abertos = listar_chamados(conn, "aberto")
    resolvidos = listar_chamados(conn, "resolvido")
    assert len(abertos) == 1
    assert len(resolvidos) == 1
    assert resolvidos[0]["solucao"] == "Reiniciado o roteador"
    assert resolvidos[0]["resolvido_em"] is not None


def test_busca_e_resumo(tmp_path):
    conn = banco_temporario(tmp_path)
    criar_chamado(conn, "Formatar notebook", solicitante="João")
    criar_chamado(conn, "Instalar Office", solicitante="Ana")

    assert len(pesquisar(conn, "notebook")) == 1
    assert len(pesquisar(conn, "Ana")) == 1
    contagem = resumo(conn)
    assert contagem["aberto"] == 2
    assert contagem["resolvido"] == 0


def test_prioridade_invalida(tmp_path):
    conn = banco_temporario(tmp_path)
    try:
        criar_chamado(conn, "Teste", prioridade="urgentissima")
        assert False, "deveria ter levantado ValueError"
    except ValueError:
        pass
