from pathlib import Path
import os
import csv

import psycopg2
from dotenv import load_dotenv



BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "database": os.getenv("DB_NAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "port": int(os.getenv("DB_PORT", "5432"))
}


# 2. CAMINHO DO CSV

PASTA_DADOS = Path(
    "/home/juniorgomes/Downloads/"
    "microdados_censo_escolar_2025_/"
    "microdados_censo_escolar_2025_v2/dados"
)

ARQUIVO_CSV = (
    PASTA_DADOS / "Tabela_Curso_Tecnico_2025_V2.csv"
)


# 3. ESTADOS SELECIONADOS

ESTADOS = {
    "MA", "PI", "CE", "RN", "PB",
    "PE", "AL", "SE", "BA",
    "MG", "ES", "RJ", "SP"
}


# 4. CONVERSÃO DE VALORES

def converter_numero(valor):

    if valor is None or valor.strip() == "":
        return 0

    return int(valor)


# 5. IMPORTAÇÃO DOS CURSOS

def importar_cursos():

    conexao = None
    cursor = None

    try:

        conexao = psycopg2.connect(**DB_CONFIG)

        cursor = conexao.cursor()

        print("Conexão com PostgreSQL estabelecida!")

        cursos = {}
        associacoes = []

        # Lê o CSV
        with ARQUIVO_CSV.open(
            encoding="latin1",
            newline=""
        ) as arquivo:

            leitor = csv.DictReader(
                arquivo,
                delimiter=";"
            )

            for linha in leitor:

                # Filtra os estados selecionados
                if linha["SG_UF"] not in ESTADOS:
                    continue

                co_entidade = int(
                    linha["CO_ENTIDADE"]
                )

                co_curso = int(
                    linha["CO_CURSO_EDUC_PROFISSIONAL"]
                )

                # Armazena cada curso apenas uma vez
                cursos[co_curso] = (
                    linha["NO_CURSO_EDUC_PROFISSIONAL"],
                    int(
                        linha[
                            "ID_AREA_CURSO_PROFISSIONAL"
                        ]
                    ),
                    linha[
                        "NO_AREA_CURSO_PROFISSIONAL"
                    ]
                )

                # Armazena os dados da associação
                associacoes.append((
                    co_entidade,
                    co_curso,
                    int(linha["NU_ANO_CENSO"]),
                    converter_numero(
                        linha["QT_CURSO_TEC"]
                    ),
                    converter_numero(
                        linha["QT_MAT_CURSO_TEC"]
                    )
                ))

        print(f"Cursos identificados: {len(cursos)}")
        print(
            f"Associações identificadas: "
            f"{len(associacoes)}"
        )

        # 6. CADASTRA OS CURSOS

        sql_cursos = """
            INSERT INTO cursos (
                co_curso,
                no_curso,
                id_area,
                no_area
            )
            VALUES (%s, %s, %s, %s)

            ON CONFLICT (co_curso)
            DO UPDATE SET
                no_curso = EXCLUDED.no_curso,
                id_area = EXCLUDED.id_area,
                no_area = EXCLUDED.no_area;
        """

        dados_cursos = [
            (
                codigo,
                nome,
                id_area,
                nome_area
            )
            for codigo, (
                nome,
                id_area,
                nome_area
            ) in cursos.items()
        ]

        cursor.executemany(
            sql_cursos,
            dados_cursos
        )

        print("Catálogo de cursos cadastrado!")

        # 7. CONSULTA OS IDs DAS INSTITUIÇÕES

        codigos_instituicoes = list({
            associacao[0]
            for associacao in associacoes
        })

        cursor.execute("""
            SELECT id, co_entidade
            FROM instituicoesensino
            WHERE co_entidade = ANY(%s);
        """, (codigos_instituicoes,))

        mapa_instituicoes = {
            co_entidade: id_instituicao
            for id_instituicao, co_entidade
            in cursor.fetchall()
        }

        # 8. CONSULTA OS IDs DOS CURSOS

        codigos_cursos = list(cursos.keys())

        cursor.execute("""
            SELECT id, co_curso
            FROM cursos
            WHERE co_curso = ANY(%s);
        """, (codigos_cursos,))

        mapa_cursos = {
            co_curso: id_curso
            for id_curso, co_curso
            in cursor.fetchall()
        }

        # 9. PREPARA AS ASSOCIAÇÕES

        dados_associacoes = []

        ignoradas = 0

        for associacao in associacoes:

            (
                co_entidade,
                co_curso,
                ano,
                quantidade_cursos,
                quantidade_matriculas
            ) = associacao

            id_instituicao = mapa_instituicoes.get(
                co_entidade
            )

            id_curso = mapa_cursos.get(
                co_curso
            )

            # Ignora associações sem correspondência
            if id_instituicao is None or id_curso is None:
                ignoradas += 1
                continue

            dados_associacoes.append((
                id_instituicao,
                id_curso,
                ano,
                quantidade_cursos,
                quantidade_matriculas
            ))

        # 10. INSERE AS ASSOCIAÇÕES

        sql_associacoes = """
            INSERT INTO instituicao_curso (
                instituicao_id,
                curso_id,
                nu_ano_censo,
                qt_curso_tec,
                qt_mat_curso_tec
            )
            VALUES (%s, %s, %s, %s, %s)

            ON CONFLICT (
                instituicao_id,
                curso_id,
                nu_ano_censo
            )
            DO UPDATE SET
                qt_curso_tec = EXCLUDED.qt_curso_tec,
                qt_mat_curso_tec =
                    EXCLUDED.qt_mat_curso_tec;
        """

        cursor.executemany(
            sql_associacoes,
            dados_associacoes
        )

        # Confirma as operações
        conexao.commit()

        print("\nImportação concluída!")
        print(f"Cursos cadastrados: {len(dados_cursos)}")
        print(
            f"Associações processadas: "
            f"{len(dados_associacoes)}"
        )
        print(f"Associações ignoradas: {ignoradas}")

    except Exception as erro:

        if conexao:
            conexao.rollback()

        print(f"Erro durante a importação: {erro}")

        raise

    finally:

        if cursor:
            cursor.close()

        if conexao:
            conexao.close()

        print("Conexão encerrada.")


# 11. EXECUÇÃO

if __name__ == "__main__":
    importar_cursos()