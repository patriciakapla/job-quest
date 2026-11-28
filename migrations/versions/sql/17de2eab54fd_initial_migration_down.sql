
-- Always test the down migration with downgrade -1 followed by upgrade head.

DROP TRIGGER IF EXISTS trg_application_updated_at ON application;
DROP TRIGGER IF EXISTS trg_users_updated_at ON users;

-- dropping a table also drops its indexes and constraints
DROP TABLE IF EXISTS application;
DROP TABLE IF EXISTS resume;
DROP TABLE IF EXISTS users;

DROP TYPE IF EXISTS salary_period_enum;
DROP TYPE IF EXISTS status_enum;

DROP FUNCTION IF EXISTS set_updated_at();

DROP DOMAIN IF EXISTS domain_email;
DROP EXTENSION IF EXISTS citext;
