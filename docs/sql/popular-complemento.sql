-- Parte 3
BEGIN;

INSERT INTO staging.complemento_consulta
    (id_consulta, id_clinica, id_medico_especialidade,
     valor_bruto, valor_desconto, solicitado_em, atendimento_iniciado_em)
SELECT
    c.id_consulta,
    (SELECT id_clinica FROM public.clinica
      ORDER BY id_clinica OFFSET (c.id_consulta % (SELECT COUNT(*) FROM public.clinica)) LIMIT 1),
    (SELECT me.id_medico_especialidade FROM public.medico_especialidade me
      WHERE me.id_medico = c.id_medico
        AND UPPER(TRIM(c.nome)) = 'CONSULTA DE ' || UPPER(TRIM(me.nome))
      ORDER BY me.id_medico_especialidade LIMIT 1),
    v.bruto,
    ROUND(v.bruto * CASE WHEN p.id_convenio IS NULL THEN 0 ELSE 0.15 END, 2),
    c.horario - w.espera,
    c.horario
FROM public.consulta c
JOIN public.paciente p ON p.id_paciente = c.id_paciente
CROSS JOIN LATERAL (SELECT ROUND((100 + random() * 400 + 0 * c.id_consulta)::NUMERIC, 2) AS bruto) v
CROSS JOIN LATERAL (SELECT ((5 + random() * 85 + 0 * c.id_consulta)::INT || ' minutes')::INTERVAL AS espera) w
WHERE c.horario IS NOT NULL
ON CONFLICT (id_consulta) DO NOTHING;

COMMIT;