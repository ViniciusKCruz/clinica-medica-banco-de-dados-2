"""
Parte 3 - Coleta automática dos tempos (ms) do benchmark nos 3 modelos.

Uso:
    pip install psycopg2-binary
    python 03-benchmark.py --dsn "host=localhost dbname=clinica user=postgres password=SENHA"

Roda cada consulta 1 vez de aquecimento + N medições (padrão 7), lê o
"Execution Time" do EXPLAIN (ANALYZE, FORMAT JSON) e grava benchmark_resultados.csv
com mínimo, mediana, média e máximo por modelo, pronto para tabela/gráfico do relatório.
"""
import argparse
import csv
import statistics

import psycopg2

CONSULTAS = {
    "OLTP (public)": """
        SELECT COALESCE(NULLIF(UPPER(TRIM(me.nome)), ''), 'NÃO INFORMADA') AS especialidade,
               CASE WHEN pa.id_convenio IS NULL THEN 'PARTICULAR'
                    ELSE COALESCE(NULLIF(UPPER(TRIM(cv.nome_convenio)), ''), 'NÃO INFORMADO') END AS convenio,
               EXTRACT(YEAR FROM c.horario)::INT AS ano,
               SUM(x.valor_bruto - x.valor_desconto) AS faturado
        FROM public.consulta c
        JOIN public.paciente pa                  ON pa.id_paciente = c.id_paciente
        LEFT JOIN public.convenio cv             ON cv.id_convenio = pa.id_convenio
        LEFT JOIN staging.complemento_consulta x ON x.id_consulta  = c.id_consulta
        LEFT JOIN public.medico_especialidade me ON me.id_medico_especialidade = x.id_medico_especialidade
        WHERE UPPER(TRIM(c.status_consulta)) = 'CONCLUIDA'
        GROUP BY 1, 2, 3 ORDER BY 3, 1, 2
    """,
    "DW Estrela (dw)": """
        SELECT m.especialidade, p.nome_convenio AS convenio, t.ano, SUM(f.valor_liquido) AS faturado
        FROM dw.fato_consulta f
        JOIN dw.dim_tempo    t ON t.sk_tempo    = f.sk_tempo
        JOIN dw.dim_medico   m ON m.sk_medico   = f.sk_medico
        JOIN dw.dim_paciente p ON p.sk_paciente = f.sk_paciente
        WHERE f.status_consulta = 'CONCLUIDA'
        GROUP BY m.especialidade, p.nome_convenio, t.ano
        ORDER BY t.ano, m.especialidade, p.nome_convenio
    """,
    "DW Floco de Neve (dw_snowflake)": """
        SELECT e.nome AS especialidade, cv.nome_convenio AS convenio, t.ano, SUM(f.valor_liquido) AS faturado
        FROM dw_snowflake.fato_consulta f
        JOIN dw_snowflake.dim_tempo         t  ON t.sk_tempo         = f.sk_tempo
        JOIN dw_snowflake.dim_medico        m  ON m.sk_medico        = f.sk_medico
        JOIN dw_snowflake.dim_especialidade e  ON e.sk_especialidade = m.sk_especialidade
        JOIN dw_snowflake.dim_paciente      p  ON p.sk_paciente      = f.sk_paciente
        JOIN dw_snowflake.dim_convenio      cv ON cv.sk_convenio     = p.sk_convenio
        WHERE f.status_consulta = 'CONCLUIDA'
        GROUP BY e.nome, cv.nome_convenio, t.ano
        ORDER BY t.ano, e.nome, cv.nome_convenio
    """,
}


def tempo_execucao_ms(cur, sql):
    cur.execute("EXPLAIN (ANALYZE, FORMAT JSON) " + sql)
    plano = cur.fetchone()[0]
    if isinstance(plano, str):  # alguns drivers devolvem texto
        import json
        plano = json.loads(plano)
    return plano[0]["Execution Time"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dsn", required=True)
    ap.add_argument("--execucoes", type=int, default=7)
    ap.add_argument("--saida", default="benchmark_resultados.csv")
    args = ap.parse_args()

    with psycopg2.connect(args.dsn) as conn, conn.cursor() as cur:
        cur.execute("ANALYZE")
        linhas = []
        for modelo, sql in CONSULTAS.items():
            tempo_execucao_ms(cur, sql)  # aquecimento (descartado)
            tempos = [tempo_execucao_ms(cur, sql) for _ in range(args.execucoes)]
            linhas.append({
                "modelo": modelo,
                "min_ms": round(min(tempos), 3),
                "mediana_ms": round(statistics.median(tempos), 3),
                "media_ms": round(statistics.mean(tempos), 3),
                "max_ms": round(max(tempos), 3),
                "medicoes_ms": " | ".join(f"{t:.3f}" for t in tempos),
            })
            print(f"{modelo:34s} mediana = {linhas[-1]['mediana_ms']:.3f} ms")

    with open(args.saida, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)
    print(f"\nResultados gravados em {args.saida}")


if __name__ == "__main__":
    main()