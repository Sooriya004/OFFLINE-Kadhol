-- Reference copy of Supabase PostgreSQL + RLS migration (synced with supabase/migrations/001_initial_schema.sql)
-- Run via `psql $DATABASE_URL -f backend/app/database/migrations/001_initial_postgresql.sql` or Supabase SQL Editor.

CREATE EXTENSION IF NOT EXISTS "pgcrypto";
-- See supabase/migrations/001_initial_schema.sql for the complete executable DDL & RLS policies.
