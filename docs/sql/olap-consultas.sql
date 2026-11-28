-- Parte 3

-- ROLL-UP 1: faturamento por ano > trimestre > mês, com subtotais
SELECT
    CASE WHEN GROUPING(t.ano)       = 1 THEN 'TOTAL GERAL' ELSE t.ano::TEXT       END AS ano,
    CASE WHEN GROUPING(t.trimestre) = 1 THEN 'TOTAL ANO'   ELSE t.trimestre::TEXT END AS trimestre,
    CASE WHEN GROUPING(t.mes)       = 1 THEN 'TOTAL TRIM.' ELSE t.mes::TEXT       END AS mes,
    COUNT(*)                  AS qtd_consultas,
    SUM(f.valor_liquido)      AS faturado
FROM dw.fato_consulta f
JOIN dw.dim_tempo t ON t.sk_tempo = f.sk_tempo
WHERE f.status_consulta = 'CONCLUIDA'
GROUP BY ROLLUP (t.ano, t.trimestre, t.mes)
ORDER BY t.ano, t.trimestre, t.mes;

-- ROLL-UP 2: faturamento por UF > cidade da clínica, com subtotais
SELECT
    CASE WHEN GROUPING(c.uf)     = 1 THEN 'TOTAL GERAL' ELSE c.uf     END AS uf,
    CASE WHEN GROUPING(c.cidade) = 1 THEN 'TOTAL UF'    ELSE c.cidade END AS cidade,
    COUNT(*)             AS qtd_consultas,
    SUM(f.valor_liquido) AS faturado
FROM dw.fato_consulta f
JOIN dw.dim_clinica c ON c.sk_clinica = f.sk_clinica
WHERE f.status_consulta = 'CONCLUIDA'
GROUP BY ROLLUP (c.uf, c.cidade)
ORDER BY c.uf, c.cidade;


-- DRILL-DOWN 1: CUBE de especialidade x convênio (todas as combinações
-- de subtotal: cada um isolado, a combinação e o total geral)
SELECT
    CASE WHEN GROUPING(m.especialidade)  = 1 THEN 'TODAS' ELSE m.especialidade  END AS especialidade,
    CASE WHEN GROUPING(p.nome_convenio)  = 1 THEN 'TODOS' ELSE p.nome_convenio  END AS convenio,
    COUNT(*)             AS qtd_consultas,
    SUM(f.valor_liquido) AS faturado
FROM dw.fato_consulta f
JOIN dw.dim_medico   m ON m.sk_medico   = f.sk_medico
JOIN dw.dim_paciente p ON p.sk_paciente = f.sk_paciente
WHERE f.status_consulta = 'CONCLUIDA'
GROUP BY CUBE (m.especialidade, p.nome_convenio)
ORDER BY GROUPING(m.especialidade), m.especialidade, GROUPING(p.nome_convenio), p.nome_convenio;


-- DRILL-DOWN 2: descendo de ano -> trimestre -> mês -> clínica (bairro)
-- cada nível aqui adiciona uma coluna ao GROUP BY (por exemplo o ano de 2026).
-- nível 1: ano
SELECT t.ano, SUM(f.valor_liquido) AS faturado
FROM dw.fato_consulta f JOIN dw.dim_tempo t ON t.sk_tempo = f.sk_tempo
WHERE f.status_consulta = 'CONCLUIDA' AND t.ano = 2026
GROUP BY t.ano;

-- nível 2: + trimestre
SELECT t.ano, t.trimestre, SUM(f.valor_liquido) AS faturado
FROM dw.fato_consulta f JOIN dw.dim_tempo t ON t.sk_tempo = f.sk_tempo
WHERE f.status_consulta = 'CONCLUIDA' AND t.ano = 2026
GROUP BY t.ano, t.trimestre ORDER BY t.trimestre;

-- nível 3: + mês
SELECT t.ano, t.trimestre, t.mes, SUM(f.valor_liquido) AS faturado
FROM dw.fato_consulta f JOIN dw.dim_tempo t ON t.sk_tempo = f.sk_tempo
WHERE f.status_consulta = 'CONCLUIDA' AND t.ano = 2026
GROUP BY t.ano, t.trimestre, t.mes ORDER BY t.trimestre, t.mes;

-- nível 4: + bairro da clínica
SELECT t.ano, t.trimestre, t.mes, c.bairro, SUM(f.valor_liquido) AS faturado
FROM dw.fato_consulta f
JOIN dw.dim_tempo   t ON t.sk_tempo   = f.sk_tempo
JOIN dw.dim_clinica c ON c.sk_clinica = f.sk_clinica
WHERE f.status_consulta = 'CONCLUIDA' AND t.ano = 2026
GROUP BY t.ano, t.trimestre, t.mes, c.bairro ORDER BY t.trimestre, t.mes, c.bairro;


-- SLICE 1: filtro fixo em UMA dimensão (eu peguei apenas o ano de 2026)
SELECT m.especialidade, COUNT(*) AS qtd_consultas, SUM(f.valor_liquido) AS faturado
FROM dw.fato_consulta f
JOIN dw.dim_tempo  t ON t.sk_tempo  = f.sk_tempo
JOIN dw.dim_medico m ON m.sk_medico = f.sk_medico
WHERE t.ano = 2026
  AND f.status_consulta = 'CONCLUIDA'
GROUP BY m.especialidade
ORDER BY faturado DESC NULLS LAST;


-- SLICE 2: filtro fixo em UMA dimensão (paciente: apenas PARTICULAR)
SELECT t.ano, t.semestre, COUNT(*) AS qtd_consultas,
       SUM(f.valor_liquido) AS faturado,
       ROUND(AVG(f.tempo_espera_minutos), 1) AS espera_media_min
FROM dw.fato_consulta f
JOIN dw.dim_tempo    t ON t.sk_tempo    = f.sk_tempo
JOIN dw.dim_paciente p ON p.sk_paciente = f.sk_paciente
WHERE p.nome_convenio = 'PARTICULAR'
  AND f.status_consulta = 'CONCLUIDA'
GROUP BY t.ano, t.semestre
ORDER BY t.ano, t.semestre;

-- DICE 1: filtros combinados em 3 dimensões (especialidade + cidade + convênio)
-- quando forem filtrar, deem preferência aos valores literais que eu inseri no código
SELECT t.ano, m.especialidade, p.cidade AS cidade_paciente, p.nome_convenio,
       COUNT(*) AS qtd_consultas, SUM(f.valor_liquido) AS faturado
FROM dw.fato_consulta f
JOIN dw.dim_tempo    t ON t.sk_tempo    = f.sk_tempo
JOIN dw.dim_medico   m ON m.sk_medico   = f.sk_medico
JOIN dw.dim_paciente p ON p.sk_paciente = f.sk_paciente
WHERE m.especialidade = 'CARDIOLOGIA'
  AND p.cidade        = 'SALVADOR'
  AND p.nome_convenio <> 'PARTICULAR'
  AND f.status_consulta = 'CONCLUIDA'
GROUP BY t.ano, m.especialidade, p.cidade, p.nome_convenio
ORDER BY t.ano, p.nome_convenio;


-- DICE 2: tempo (2 anos, 1º semestre) + médico (lista de especialidades) + UF
SELECT t.ano, t.trimestre, m.especialidade, m.uf AS uf_medico,
       COUNT(*) AS qtd_consultas, SUM(f.valor_liquido) AS faturado
FROM dw.fato_consulta f
JOIN dw.dim_tempo  t ON t.sk_tempo  = f.sk_tempo
JOIN dw.dim_medico m ON m.sk_medico = f.sk_medico
WHERE t.ano IN (2025, 2026)
  AND t.semestre = 1
  AND m.especialidade IN ('CARDIOLOGIA', 'PEDIATRIA', 'DERMATOLOGIA')
  AND f.status_consulta = 'CONCLUIDA'
GROUP BY t.ano, t.trimestre, m.especialidade, m.uf
ORDER BY t.ano, t.trimestre, m.especialidade, m.uf;


-- PIVOT 1: especialidade nas linhas, trimestres nas colunas (FILTER)
SELECT m.especialidade,
       SUM(f.valor_liquido) FILTER (WHERE t.trimestre = 1) AS trim_1,
       SUM(f.valor_liquido) FILTER (WHERE t.trimestre = 2) AS trim_2,
       SUM(f.valor_liquido) FILTER (WHERE t.trimestre = 3) AS trim_3,
       SUM(f.valor_liquido) FILTER (WHERE t.trimestre = 4) AS trim_4,
       SUM(f.valor_liquido)                                AS total
FROM dw.fato_consulta f
JOIN dw.dim_tempo  t ON t.sk_tempo  = f.sk_tempo
JOIN dw.dim_medico m ON m.sk_medico = f.sk_medico
WHERE t.ano = 2026
  AND f.status_consulta = 'CONCLUIDA'
GROUP BY m.especialidade
ORDER BY total DESC NULLS LAST;


-- PIVOT 2: ano nas linhas, status da consulta nas colunas (contagem + taxa)
SELECT t.ano,
       COUNT(*) FILTER (WHERE f.status_consulta = 'CONCLUIDA') AS concluidas,
       COUNT(*) FILTER (WHERE f.status_consulta = 'CANCELADA') AS canceladas,
       COUNT(*)                                                AS total,
       ROUND(100.0 * COUNT(*) FILTER (WHERE f.status_consulta = 'CANCELADA') / COUNT(*), 1)
                                                               AS pct_canceladas
FROM dw.fato_consulta f
JOIN dw.dim_tempo t ON t.sk_tempo = f.sk_tempo
GROUP BY t.ano
ORDER BY t.ano;