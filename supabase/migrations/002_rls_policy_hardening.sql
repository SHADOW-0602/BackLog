-- 002 — RLS policy hardening
--
-- Fixes two Supabase Database Linter warnings:
--   0003 auth_rls_initplan            — auth.uid() re-evaluated per row
--   0006 multiple_permissive_policies — a FOR ALL policy plus a FOR SELECT policy
--
-- Rewrites each student-owned table's policies as one policy per action, with
-- auth.uid() wrapped in (select ...) so Postgres evaluates it once per query.
-- Idempotent: every existing policy is dropped before the rebuild.

DO $$
DECLARE
    target text;
    pol record;
    owner_col text;
    owner_val text;
    targets text[] := ARRAY[
        'profiles', 'subjects', 'documents', 'document_chunks', 'academic_events',
        'study_tasks', 'topics', 'topic_progress', 'ai_conversations',
        'processing_jobs', 'change_proposals', 'change_log', 'paper_topics'
    ];
BEGIN
    FOREACH target IN ARRAY targets LOOP
        -- profiles is keyed on its own id; document_chunks has no user_id at all.
        IF target = 'profiles' THEN
            owner_col := 'id';
        ELSIF target = 'document_chunks' THEN
            owner_col := NULL;
        ELSE
            owner_col := 'user_id';
        END IF;

        -- Drop every existing policy on the table so the rebuild is idempotent.
        FOR pol IN
            SELECT policyname FROM pg_policies
            WHERE schemaname = 'public' AND tablename = target
        LOOP
            EXECUTE format('DROP POLICY IF EXISTS %I ON %I', pol.policyname, target);
        END LOOP;

        -- change_log is an append-only audit trail: readable, never client-writable.
        IF target = 'change_log' THEN
            EXECUTE format(
                'CREATE POLICY %I ON %I FOR SELECT TO authenticated '
                'USING (EXISTS (SELECT 1 FROM change_proposals cp '
                'WHERE cp.id = change_log.change_proposal_id '
                'AND (select auth.uid()) = cp.user_id))',
                'change_log read own', target);
            CONTINUE;
        END IF;

        -- document_chunks is owned transitively, through its parent document.
        IF owner_col IS NULL THEN
            EXECUTE format(
                'CREATE POLICY %I ON %I FOR SELECT TO authenticated '
                'USING (EXISTS (SELECT 1 FROM documents d '
                'WHERE d.id = document_chunks.document_id '
                'AND (select auth.uid()) = d.user_id))',
                'chunks read own', target);
            EXECUTE format(
                'CREATE POLICY %I ON %I FOR INSERT TO authenticated '
                'WITH CHECK (EXISTS (SELECT 1 FROM documents d '
                'WHERE d.id = document_chunks.document_id '
                'AND (select auth.uid()) = d.user_id))',
                'chunks insert own', target);
            EXECUTE format(
                'CREATE POLICY %I ON %I FOR UPDATE TO authenticated '
                'USING (EXISTS (SELECT 1 FROM documents d '
                'WHERE d.id = document_chunks.document_id '
                'AND (select auth.uid()) = d.user_id)) '
                'WITH CHECK (EXISTS (SELECT 1 FROM documents d '
                'WHERE d.id = document_chunks.document_id '
                'AND (select auth.uid()) = d.user_id))',
                'chunks update own', target);
            EXECUTE format(
                'CREATE POLICY %I ON %I FOR DELETE TO authenticated '
                'USING (EXISTS (SELECT 1 FROM documents d '
                'WHERE d.id = document_chunks.document_id '
                'AND (select auth.uid()) = d.user_id))',
                'chunks delete own', target);
            CONTINUE;
        END IF;

        owner_val := format('(select auth.uid()) = %I', owner_col);

        EXECUTE format(
            'CREATE POLICY %I ON %I FOR SELECT TO authenticated USING (%s)',
            target || ' read own', target, owner_val);
        EXECUTE format(
            'CREATE POLICY %I ON %I FOR INSERT TO authenticated WITH CHECK (%s)',
            target || ' insert own', target, owner_val);
        EXECUTE format(
            'CREATE POLICY %I ON %I FOR UPDATE TO authenticated USING (%s) WITH CHECK (%s)',
            target || ' update own', target, owner_val, owner_val);
        EXECUTE format(
            'CREATE POLICY %I ON %I FOR DELETE TO authenticated USING (%s)',
            target || ' delete own', target, owner_val);
    END LOOP;
END $$;