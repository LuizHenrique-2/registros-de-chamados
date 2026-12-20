#!/usr/bin/env python3
"""Registro de chamados de suporte técnico.

Aplicação de linha de comando em Python com SQLite para registrar,
acompanhar e resolver chamados de suporte — o mesmo fluxo de
recebimento, registro e resolução usado no atendimento de TI.

Uso:
    python chamados.py novo "Impressora não imprime" --solicitante "Maria" --prioridade alta
    python chamados.py listar
    python chamados.py listar --status aberto
    python chamados.py ver 1
    python chamados.py status 1 em_andamento
    python chamados.py resolver 1 --solucao "Reiniciado o spooler de impressão"
    python chamados.py buscar impressora
    python chamados.py exportar chamados.csv
    python chamados.py resumo
"""

import argparse
import csv
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

BANCO_PADRAO = Path(__file__).with_name("chamados.db")

STATUS_VALIDOS = ("aberto", "em_andamento", "resolvido", "cancelado")
PRIORIDADES = ("baixa", "media", "alta", "critica")


def conectar(caminho=BANCO_PADRAO):
    conn = sqlite3.connect(caminho)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS chamados (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            descricao TEXT NOT NULL DEFAULT '',
            solicitante TEXT NOT NULL DEFAULT '',
            prioridade TEXT NOT NULL DEFAULT 'media',
            status TEXT NOT NULL DEFAULT 'aberto',
            solucao TEXT NOT NULL DEFAULT '',
            criado_em TEXT NOT NULL,
            atualizado_em TEXT NOT NULL,
            resolvido_em TEXT
        )
        """
    )
    return conn


def agora():
    return datetime.now().isoformat(timespec="seconds")


def criar_chamado(conn, titulo, descricao="", solicitante="", prioridade="media"):
    if prioridade not in PRIORIDADES:
        raise ValueError(f"Prioridade inválida: {prioridade}. Use {', '.join(PRIORIDADES)}.")
    instante = agora()
    cursor = conn.execute(
        "INSERT INTO chamados (titulo, descricao, solicitante, prioridade, criado_em, atualizado_em)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (titulo, descricao, solicitante, prioridade, instante, instante),
    )
    conn.commit()
    return cursor.lastrowid


def buscar_chamado(conn, chamado_id):
    return conn.execute("SELECT * FROM chamados WHERE id = ?", (chamado_id,)).fetchone()


def listar_chamados(conn, status=None):
    if status:
        if status not in STATUS_VALIDOS:
            raise ValueError(f"Status inválido: {status}. Use {', '.join(STATUS_VALIDOS)}.")
        return conn.execute(
            "SELECT * FROM chamados WHERE status = ? ORDER BY criado_em DESC", (status,)
        ).fetchall()
    return conn.execute("SELECT * FROM chamados ORDER BY criado_em DESC").fetchall()


def pesquisar(conn, termo):
    padrao = f"%{termo}%"
    return conn.execute(
        "SELECT * FROM chamados WHERE titulo LIKE ? OR descricao LIKE ? OR solicitante LIKE ?"
        " ORDER BY criado_em DESC",
        (padrao, padrao, padrao),
    ).fetchall()


def alterar_status(conn, chamado_id, novo_status, solucao=""):
    if novo_status not in STATUS_VALIDOS:
        raise ValueError(f"Status inválido: {novo_status}. Use {', '.join(STATUS_VALIDOS)}.")
    if buscar_chamado(conn, chamado_id) is None:
        raise ValueError(f"Chamado {chamado_id} não encontrado.")
    instante = agora()
    resolvido_em = instante if novo_status == "resolvido" else None
    conn.execute(
        "UPDATE chamados SET status = ?, solucao = CASE WHEN ? != '' THEN ? ELSE solucao END,"
        " atualizado_em = ?, resolvido_em = ? WHERE id = ?",
        (novo_status, solucao, solucao, instante, resolvido_em, chamado_id),
    )
    conn.commit()


def resumo(conn):
    linhas = conn.execute(
        "SELECT status, COUNT(*) AS total FROM chamados GROUP BY status"
    ).fetchall()
    contagem = {status: 0 for status in STATUS_VALIDOS}
    for linha in linhas:
        contagem[linha["status"]] = linha["total"]
    return contagem


def exportar_csv(conn, destino):
    chamados = listar_chamados(conn)
    with open(destino, "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(
            ["id", "titulo", "descricao", "solicitante", "prioridade", "status",
             "solucao", "criado_em", "atualizado_em", "resolvido_em"]
        )
        for chamado in chamados:
            escritor.writerow([chamado[campo] for campo in chamado.keys()])
    return len(chamados)


def formatar_linha(chamado):
    return (
        f"#{chamado['id']} [{chamado['status']}] ({chamado['prioridade']}) "
        f"{chamado['titulo']} — {chamado['solicitante'] or 'sem solicitante'}"
    )


def formatar_detalhe(chamado):
    linhas = [
        f"Chamado #{chamado['id']}: {chamado['titulo']}",
        f"  Status: {chamado['status']} | Prioridade: {chamado['prioridade']}",
        f"  Solicitante: {chamado['solicitante'] or '-'}",
        f"  Descrição: {chamado['descricao'] or '-'}",
        f"  Criado em: {chamado['criado_em']} | Atualizado em: {chamado['atualizado_em']}",
    ]
    if chamado["solucao"]:
        linhas.append(f"  Solução: {chamado['solucao']}")
    if chamado["resolvido_em"]:
        linhas.append(f"  Resolvido em: {chamado['resolvido_em']}")
    return "\n".join(linhas)


def montar_parser():
    parser = argparse.ArgumentParser(description="Registro de chamados de suporte técnico")
    parser.add_argument("--banco", default=str(BANCO_PADRAO), help="Caminho do banco SQLite")
    sub = parser.add_subparsers(dest="comando", required=True)

    novo = sub.add_parser("novo", help="Abrir um chamado")
    novo.add_argument("titulo")
    novo.add_argument("--descricao", default="")
    novo.add_argument("--solicitante", default="")
    novo.add_argument("--prioridade", default="media", choices=PRIORIDADES)

    listar = sub.add_parser("listar", help="Listar chamados")
    listar.add_argument("--status", choices=STATUS_VALIDOS)

    ver = sub.add_parser("ver", help="Ver detalhes de um chamado")
    ver.add_argument("id", type=int)

    status = sub.add_parser("status", help="Alterar o status de um chamado")
    status.add_argument("id", type=int)
    status.add_argument("novo_status", choices=STATUS_VALIDOS)

    resolver = sub.add_parser("resolver", help="Marcar um chamado como resolvido")
    resolver.add_argument("id", type=int)
    resolver.add_argument("--solucao", default="")

    buscar = sub.add_parser("buscar", help="Buscar por título, descrição ou solicitante")
    buscar.add_argument("termo")

    exportar = sub.add_parser("exportar", help="Exportar todos os chamados para CSV")
    exportar.add_argument("destino")

    sub.add_parser("resumo", help="Contagem de chamados por status")
    return parser


def main(argv=None):
    args = montar_parser().parse_args(argv)
    conn = conectar(args.banco)
    try:
        if args.comando == "novo":
            chamado_id = criar_chamado(
                conn, args.titulo, args.descricao, args.solicitante, args.prioridade
            )
            print(f"Chamado #{chamado_id} aberto: {args.titulo}")
        elif args.comando == "listar":
            chamados = listar_chamados(conn, args.status)
            if not chamados:
                print("Nenhum chamado encontrado.")
            for chamado in chamados:
                print(formatar_linha(chamado))
        elif args.comando == "ver":
            chamado = buscar_chamado(conn, args.id)
            if chamado is None:
                print(f"Chamado {args.id} não encontrado.", file=sys.stderr)
                return 1
            print(formatar_detalhe(chamado))
        elif args.comando == "status":
            alterar_status(conn, args.id, args.novo_status)
            print(f"Chamado #{args.id} agora está: {args.novo_status}")
        elif args.comando == "resolver":
            alterar_status(conn, args.id, "resolvido", args.solucao)
            print(f"Chamado #{args.id} resolvido.")
        elif args.comando == "buscar":
            chamados = pesquisar(conn, args.termo)
            if not chamados:
                print("Nenhum chamado encontrado.")
            for chamado in chamados:
                print(formatar_linha(chamado))
        elif args.comando == "exportar":
            total = exportar_csv(conn, args.destino)
            print(f"{total} chamado(s) exportado(s) para {args.destino}")
        elif args.comando == "resumo":
            for status, total in resumo(conn).items():
                print(f"{status}: {total}")
    except ValueError as erro:
        print(str(erro), file=sys.stderr)
        return 1
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
