-- Consultas para mostrar o resultado da carga (database dw_universidade)

-- 1. Linhas por tabela
SELECT 'dim_departamento' tabela, count(*) FROM estrela.dim_departamento
UNION ALL SELECT 'dim_semestre', count(*) FROM estrela.dim_semestre
UNION ALL SELECT 'dim_disciplina', count(*) FROM estrela.dim_disciplina
UNION ALL SELECT 'dim_professor', count(*) FROM estrela.dim_professor
UNION ALL SELECT 'fato_turma', count(*) FROM estrela.fato_turma;

-- 2. Linhas da fato por fonte
SELECT fonte, count(*) linhas, count(DISTINCT id_turma_origem) turmas FROM estrela.fato_turma GROUP BY fonte;

-- 3. Turmas e alunos matriculados por semestre (sem duplicar turmas com 2+ professores)
SELECT s.ano, s.periodo, count(*) turmas, sum(qtd_matriculados) matriculados
FROM (SELECT DISTINCT fonte, id_turma_origem, sk_semestre, qtd_matriculados FROM estrela.fato_turma) f
JOIN estrela.dim_semestre s USING (sk_semestre)
GROUP BY s.ano, s.periodo ORDER BY s.ano, s.periodo;

-- 4. Top 10 departamentos por número de turmas ofertadas em 2025
SELECT d.cod_depto, d.nome, count(DISTINCT f.id_turma_origem) turmas
FROM estrela.fato_turma f
JOIN estrela.dim_departamento d USING (sk_departamento)
JOIN estrela.dim_semestre s USING (sk_semestre)
WHERE s.ano = 2025
GROUP BY d.cod_depto, d.nome ORDER BY turmas DESC LIMIT 10;

-- 5. Turmas por jornada e formação do professor
SELECT p.tipo_jornada, p.formacao, count(*) FROM estrela.fato_turma f
JOIN estrela.dim_professor p USING (sk_professor)
GROUP BY 1, 2 ORDER BY 3 DESC;

-- 6. Turmas do banco universidade com as métricas de notas vindas do MongoDB
SELECT f.id_turma_origem, d.codigo, d.nome disciplina, p.nome professor, s.ano, s.periodo,
       f.qtd_matriculados, f.media_notas, f.qtd_aprovados, f.qtd_reprovados
FROM estrela.fato_turma f
JOIN estrela.dim_disciplina d USING (sk_disciplina)
JOIN estrela.dim_semestre s USING (sk_semestre)
LEFT JOIN estrela.dim_professor p USING (sk_professor)
WHERE f.fonte = 'UNIVERSIDADE'
ORDER BY f.id_turma_origem::int;
