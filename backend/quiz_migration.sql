-- Run once against quiz_lab5 after the Lab 5 schema has been installed.
BEGIN;
ALTER TABLE tests ADD COLUMN IF NOT EXISTS subject VARCHAR(100) NOT NULL DEFAULT 'Навчання';
ALTER TABLE tests ADD COLUMN IF NOT EXISTS description VARCHAR(500);
ALTER TABLE users ADD COLUMN IF NOT EXISTS display_name VARCHAR(100);
CREATE TABLE IF NOT EXISTS archived_tests (
    test_id BIGINT PRIMARY KEY REFERENCES tests(id) ON DELETE CASCADE,
    archived_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS archived_tests_test_idx ON archived_tests(test_id);
COMMIT;
