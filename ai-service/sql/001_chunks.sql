-- One row per piece ("chunk") of an official document.
-- Safe to run more than once.

CREATE SCHEMA IF NOT EXISTS extensions;
CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions;

CREATE TABLE IF NOT EXISTS public.chunks (
    id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document      text NOT NULL,
    page          integer NOT NULL CHECK (page > 0), -- PDF page where the chunk starts
    page_end      integer NOT NULL,                  -- PDF page where it ends
    section       text,                              -- NULL when no section or rule was found
    content       text NOT NULL,
    embedding     extensions.vector(384) NOT NULL,   -- size of bge-small-en-v1.5
    content_hash  text NOT NULL UNIQUE,              -- stops duplicates on re-ingestion
    -- PostgreSQL fills this in itself, so it can never be out of date.
    search_vector tsvector GENERATED ALWAYS AS
        (to_tsvector('english', coalesce(section, '') || ' ' || content)) STORED,
    created_at    timestamptz NOT NULL DEFAULT now(),
    CHECK (page_end >= page)
);

-- Makes full-text search fast.
CREATE INDEX IF NOT EXISTS chunks_search_vector_idx
    ON public.chunks USING gin (search_vector);

-- There is no vector index on purpose. pgvector's exact search has perfect
-- recall, and our few documents should produce a small table.

-- Supabase can expose public tables through its own web API. Block that:
-- only our server, connected as the table owner, may read this table.
ALTER TABLE public.chunks ENABLE ROW LEVEL SECURITY;
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        REVOKE ALL ON public.chunks FROM anon;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        REVOKE ALL ON public.chunks FROM authenticated;
    END IF;
END $$;
