-- Parte 3

-- Atualiza estatísticas para o planner ser justo com os três modelos
ANALYZE;

-- 1) OLTP (schema public)
-- Os valores e o vínculo consulta -> especialidade não existem em public.consulta: vêm de staging.complemento_consulta (mesma origem do ETL)
-- A normalização (UPPER/TRIM/COALESCE) replica a que o ETL aplica
EXPLAIN (ANALYZE, BUFFERS)
SELECT COALESCE(NULLIF(UPPER(TRIM(me.nome)), ''), 'NÃO INFORMADA')       AS especialidade,
       CASE WHEN pa.id_convenio IS NULL THEN 'PARTICULAR'
            ELSE COALESCE(NULLIF(UPPER(TRIM(cv.nome_convenio)), ''), 'NÃO INFORMADO') END AS convenio,
       EXTRACT(YEAR FROM c.horario)::INT                                 AS ano,
       SUM(x.valor_bruto - x.valor_desconto)                             AS faturado
FROM public.consulta c
JOIN public.paciente pa                  ON pa.id_paciente = c.id_paciente
LEFT JOIN public.convenio cv             ON cv.id_convenio = pa.id_convenio
LEFT JOIN staging.complemento_consulta x ON x.id_consulta  = c.id_consulta
LEFT JOIN public.medico_especialidade me ON me.id_medico_especialidade = x.id_medico_especialidade
WHERE UPPER(TRIM(c.status_consulta)) = 'CONCLUIDA'
GROUP BY 1, 2, 3
ORDER BY 3, 1, 2;


-- 2) DW Estrela (schema dw): 3 JOINs, dimensões desnormalizadas
EXPLAIN (ANALYZE, BUFFERS)
SELECT m.especialidade, p.nome_convenio AS convenio, t.ano,
       SUM(f.valor_liquido) AS faturado
FROM dw.fato_consulta f
JOIN dw.dim_tempo    t ON t.sk_tempo    = f.sk_tempo
JOIN dw.dim_medico   m ON m.sk_medico   = f.sk_medico
JOIN dw.dim_paciente p ON p.sk_paciente = f.sk_paciente
WHERE f.status_consulta = 'CONCLUIDA'
GROUP BY m.especialidade, p.nome_convenio, t.ano
ORDER BY t.ano, m.especialidade, p.nome_convenio;


-- 3) DW Floco de Neve (schema dw_snowflake): 5 JOINs (+ dim_especialidade e + dim_convenio)
EXPLAIN (ANALYZE, BUFFERS)
SELECT e.nome AS especialidade, cv.nome_convenio AS convenio, t.ano,
       SUM(f.valor_liquido) AS faturado
FROM dw_snowflake.fato_consulta f
JOIN dw_snowflake.dim_tempo         t  ON t.sk_tempo          = f.sk_tempo
JOIN dw_snowflake.dim_medico        m  ON m.sk_medico         = f.sk_medico
JOIN dw_snowflake.dim_especialidade e  ON e.sk_especialidade  = m.sk_especialidade
JOIN dw_snowflake.dim_paciente      p  ON p.sk_paciente       = f.sk_paciente
JOIN dw_snowflake.dim_convenio      cv ON cv.sk_convenio      = p.sk_convenio
WHERE f.status_consulta = 'CONCLUIDA'
GROUP BY e.nome, cv.nome_convenio, t.ano
ORDER BY t.ano, e.nome, cv.nome_convenio;