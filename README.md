# Registro de Chamados de Suporte

Aplicação de linha de comando em **Python** com **SQLite** para registrar e acompanhar chamados de suporte técnico: abertura, priorização, andamento, resolução com registro da solução, busca e exportação para CSV.

Projeto de estudo de Luiz Henrique Morais de Oliveira, estudante de Ciência da Computação e aspirante a suporte de TI, inspirado no fluxo real de atendimento: receber, registrar e resolver chamados.

## Funcionalidades

- Abrir chamado com título, descrição, solicitante e prioridade (baixa, média, alta, crítica)
- Listar chamados, com filtro por status (aberto, em andamento, resolvido, cancelado)
- Ver detalhes de um chamado
- Alterar status e resolver registrando a solução aplicada
- Buscar por título, descrição ou solicitante
- Resumo com a contagem de chamados por status
- Exportar todos os chamados para CSV
- Banco SQLite criado automaticamente, sem dependências externas

## Como usar

Requer Python 3.10 ou mais recente. Não precisa instalar nada.

```bash
# Abrir um chamado
python chamados.py novo "Impressora não imprime" --solicitante "Maria" --prioridade alta --descricao "Fila de impressão travada"

# Listar chamados abertos
python chamados.py listar --status aberto

# Ver detalhes
python chamados.py ver 1

# Colocar em andamento e depois resolver
python chamados.py status 1 em_andamento
python chamados.py resolver 1 --solucao "Reiniciado o spooler de impressão"

# Buscar e resumir
python chamados.py buscar impressora
python chamados.py resumo

# Exportar para planilha
python chamados.py exportar chamados.csv
```

O banco fica no arquivo `chamados.db`, criado ao lado do script na primeira execução. Para usar outro caminho: `python chamados.py --banco outro.db listar`.

## Testes

```bash
pip install pytest
pytest
```

## Estrutura

```
chamados.py            # aplicação (CLI + regras + SQLite)
tests/test_chamados.py # testes automatizados
```

## Próximos passos

- [ ] Interface web simples com Flask
- [ ] Relatório de tempo médio de resolução
- [ ] Categorias de chamado (hardware, software, rede, acesso)
