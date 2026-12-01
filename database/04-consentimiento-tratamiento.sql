
-- =========================================================
-- HardwareX: evidencia de autorizacion de tratamiento
-- Version inicial de politica: 1.0
-- =========================================================

CREATE TABLE IF NOT EXISTS public.consentimiento_tratamiento (
    id_consentimiento integer NOT NULL,
    id_usuario_fk integer NOT NULL,
    aceptado boolean NOT NULL,
    fecha_aceptacion timestamp with time zone NOT NULL DEFAULT now(),
    version_politica character varying(20) NOT NULL
);

CREATE SEQUENCE IF NOT EXISTS public.consentimiento_tratamiento_id_consentimiento_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

ALTER SEQUENCE public.consentimiento_tratamiento_id_consentimiento_seq
    OWNED BY public.consentimiento_tratamiento.id_consentimiento;

ALTER TABLE ONLY public.consentimiento_tratamiento
    ALTER COLUMN id_consentimiento
    SET DEFAULT nextval('public.consentimiento_tratamiento_id_consentimiento_seq'::regclass);

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'consentimiento_tratamiento_pkey'
          AND conrelid = 'public.consentimiento_tratamiento'::regclass
    ) THEN
        ALTER TABLE ONLY public.consentimiento_tratamiento
            ADD CONSTRAINT consentimiento_tratamiento_pkey
            PRIMARY KEY (id_consentimiento);
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'consentimiento_tratamiento_usuario_fk'
          AND conrelid = 'public.consentimiento_tratamiento'::regclass
    ) THEN
        ALTER TABLE ONLY public.consentimiento_tratamiento
            ADD CONSTRAINT consentimiento_tratamiento_usuario_fk
            FOREIGN KEY (id_usuario_fk)
            REFERENCES public.usuario(id_usuario)
            ON DELETE RESTRICT;
    END IF;
END
$$;

CREATE INDEX IF NOT EXISTS consentimiento_tratamiento_usuario_idx
    ON public.consentimiento_tratamiento USING btree (id_usuario_fk);

SELECT setval(
    'public.consentimiento_tratamiento_id_consentimiento_seq'::regclass,
    COALESCE(
        (SELECT MAX(id_consentimiento)
            FROM public.consentimiento_tratamiento),
        0
    ) + 1,
    false
);
