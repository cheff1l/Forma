-- Run once in quiz_lab5 after quiz_migration.sql. Existing tests remain single-choice.
BEGIN;
ALTER TABLE tests ADD COLUMN IF NOT EXISTS question_type VARCHAR(16) NOT NULL DEFAULT 'single';
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'tests_question_type_check') THEN
    ALTER TABLE tests ADD CONSTRAINT tests_question_type_check
      CHECK (question_type IN ('single', 'multiple', 'matching', 'mixed'));
  END IF;
END $$;
ALTER TABLE questions ADD COLUMN IF NOT EXISTS question_type VARCHAR(16) NOT NULL DEFAULT 'single';
ALTER TABLE questions ADD COLUMN IF NOT EXISTS match_targets JSONB;
ALTER TABLE questions ADD COLUMN IF NOT EXISTS match_correct JSONB;
DROP INDEX IF EXISTS answer_options_one_correct_per_question;
CREATE OR REPLACE FUNCTION enforce_single_correct_option() RETURNS TRIGGER AS $$
BEGIN
  IF NEW.is_correct AND EXISTS (
    SELECT 1 FROM questions q WHERE q.id = NEW.question_id AND q.question_type = 'single'
  ) AND EXISTS (
    SELECT 1 FROM answer_options ao WHERE ao.question_id = NEW.question_id
      AND ao.is_correct AND ao.id <> NEW.id
  ) THEN
    RAISE EXCEPTION 'Single-choice question % has more than one correct option', NEW.question_id;
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;
DROP TRIGGER IF EXISTS single_correct_option ON answer_options;
CREATE TRIGGER single_correct_option BEFORE INSERT OR UPDATE ON answer_options
FOR EACH ROW EXECUTE FUNCTION enforce_single_correct_option();
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'questions_question_type_check') THEN
    ALTER TABLE questions ADD CONSTRAINT questions_question_type_check
      CHECK (question_type IN ('single', 'multiple', 'matching'));
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS question_responses (
  attempt_id BIGINT NOT NULL REFERENCES test_attempts(id) ON DELETE CASCADE,
  question_id BIGINT NOT NULL REFERENCES questions(id) ON DELETE RESTRICT,
  response JSONB NOT NULL,
  PRIMARY KEY (attempt_id, question_id)
);
CREATE TABLE IF NOT EXISTS attempt_scores (
  attempt_id BIGINT PRIMARY KEY REFERENCES test_attempts(id) ON DELETE CASCADE,
  correct_answers BIGINT NOT NULL CHECK (correct_answers >= 0)
);

CREATE OR REPLACE FUNCTION validate_question_response() RETURNS TRIGGER AS $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM test_attempts a JOIN questions q ON q.test_id = a.test_id
    WHERE a.id = NEW.attempt_id AND q.id = NEW.question_id AND a.completed_at IS NULL
  ) THEN
    RAISE EXCEPTION 'Response does not belong to an unfinished attempt';
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;
DROP TRIGGER IF EXISTS question_response_same_test ON question_responses;
CREATE TRIGGER question_response_same_test BEFORE INSERT OR UPDATE ON question_responses
FOR EACH ROW EXECUTE FUNCTION validate_question_response();
CREATE OR REPLACE FUNCTION protect_format_history() RETURNS TRIGGER AS $$
DECLARE attempt_key BIGINT;
BEGIN
  attempt_key := CASE WHEN TG_OP = 'INSERT' THEN NEW.attempt_id ELSE OLD.attempt_id END;
  IF EXISTS (SELECT 1 FROM test_attempts WHERE id = attempt_key AND completed_at IS NOT NULL) THEN
    RAISE EXCEPTION 'Completed attempt % is immutable', attempt_key;
  END IF;
  IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;
DROP TRIGGER IF EXISTS completed_responses_are_immutable ON question_responses;
CREATE TRIGGER completed_responses_are_immutable BEFORE UPDATE OR DELETE ON question_responses
FOR EACH ROW EXECUTE FUNCTION protect_format_history();
DROP TRIGGER IF EXISTS completed_scores_are_immutable ON attempt_scores;
CREATE TRIGGER completed_scores_are_immutable BEFORE UPDATE OR DELETE ON attempt_scores
FOR EACH ROW EXECUTE FUNCTION protect_format_history();

CREATE OR REPLACE FUNCTION validate_attempt_completion() RETURNS TRIGGER AS $$
DECLARE question_total BIGINT; answer_total BIGINT;
BEGIN
  IF NEW.completed_at IS NOT NULL AND OLD.completed_at IS NULL THEN
    SELECT count(*) INTO question_total FROM questions WHERE test_id = NEW.test_id;
    SELECT count(DISTINCT question_id) INTO answer_total FROM (
      SELECT question_id FROM attempt_answers WHERE attempt_id = NEW.id
      UNION ALL
      SELECT question_id FROM question_responses WHERE attempt_id = NEW.id
    ) answered;
    IF question_total = 0 OR answer_total <> question_total THEN
      RAISE EXCEPTION 'Attempt % has % answers for % questions', NEW.id, answer_total, question_total;
    END IF;
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE VIEW v_attempt_results AS
WITH question_counts AS (
  SELECT test_id, count(*) AS total_questions FROM questions GROUP BY test_id
), old_answers AS (
  SELECT aa.attempt_id, count(*) AS answered_questions,
         count(*) FILTER (WHERE ao.is_correct) AS correct_answers
  FROM attempt_answers aa JOIN answer_options ao ON ao.id = aa.option_id
  GROUP BY aa.attempt_id
), new_answers AS (
  SELECT attempt_id, count(*) AS answered_questions
  FROM question_responses GROUP BY attempt_id
)
SELECT a.id AS attempt_id, a.user_id, a.test_id, a.started_at, a.completed_at,
       COALESCE(qc.total_questions, 0) AS total_questions,
       COALESCE(oa.answered_questions, 0) + COALESCE(na.answered_questions, 0) AS answered_questions,
       COALESCE(s.correct_answers, oa.correct_answers, 0) AS correct_answers,
       CASE WHEN a.completed_at IS NOT NULL AND qc.total_questions > 0
            THEN round(100.0 * COALESCE(s.correct_answers, oa.correct_answers, 0) / qc.total_questions, 2)
            ELSE NULL END AS score_percent
FROM test_attempts a
LEFT JOIN question_counts qc ON qc.test_id = a.test_id
LEFT JOIN old_answers oa ON oa.attempt_id = a.id
LEFT JOIN new_answers na ON na.attempt_id = a.id
LEFT JOIN attempt_scores s ON s.attempt_id = a.id;
COMMIT;
