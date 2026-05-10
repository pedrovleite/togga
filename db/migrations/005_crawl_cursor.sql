-- Cursor de paginação por tribunal. Cada noite o spider arrancava em
-- Start=1 e o CLOSESPIDER_TIMEOUT matava-o antes do final, portanto
-- re-explorava as mesmas primeiras páginas todas as noites. Esta tabela
-- guarda onde a última run parou para a seguinte retomar daí.

CREATE TABLE IF NOT EXISTS public.crawl_cursor (
    tribunal                       VARCHAR(10) PRIMARY KEY,
    last_start                     INT NOT NULL DEFAULT 1,
    last_run_started_at            TIMESTAMP,
    last_run_finished_at           TIMESTAMP,
    last_completed_full_pass_at    TIMESTAMP,
    updated_at                     TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Bootstrap row por cada tribunal conhecido (idempotente).
INSERT INTO public.crawl_cursor (tribunal, last_start) VALUES
    ('STJ', 1), ('STA', 1), ('TC', 1), ('TCON', 1),
    ('TRL', 1), ('TRP', 1), ('TRC', 1), ('TRG', 1), ('TRE', 1),
    ('TCAS', 1), ('TCAN', 1)
ON CONFLICT (tribunal) DO NOTHING;
