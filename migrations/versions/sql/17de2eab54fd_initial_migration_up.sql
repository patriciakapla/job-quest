CREATE EXTENSION IF NOT EXISTS citext;

CREATE DOMAIN domain_email AS citext 
    CHECK(VALUE ~ '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$');


CREATE TABLE users (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    google_id VARCHAR(50),
    first_name VARCHAR(50) NOT NULL, 
    last_name VARCHAR(50) NOT NULL, 
    email domain_email NOT NULL, 
    birth_date DATE DEFAULT NULL, 
    custom_status TEXT[] DEFAULT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 

    CONSTRAINT pk_users PRIMARY KEY (id),
    CONSTRAINT uq_users_email UNIQUE (email),
    CONSTRAINT uq_users_google_id UNIQUE (google_id)
);


CREATE TABLE resume (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    name VARCHAR(150) NOT NULL, 
    object_key VARCHAR NOT NULL, 
    size_bytes INTEGER NOT NULL, 
    uploaded_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    
    CONSTRAINT pk_resume PRIMARY KEY (id), 
    CONSTRAINT fk_resume_users FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
    CONSTRAINT uq_resume_object_key UNIQUE (object_key),
    CONSTRAINT chk_resume_size_limit CHECK (size_bytes > 0 AND size_bytes <= (2 * 1024 * 1024)) 
);

CREATE TYPE salary_period_enum AS ENUM ('monthly', 'annual');
CREATE TYPE status_enum AS ENUM ('saved', 'applied', 'screening', 'interview', 'technical_test', 'offer', 'rejected', 'withdrawn', 'other');

CREATE TABLE application (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL,
    title VARCHAR(150) NOT NULL, 
    resume_id UUID, 
    company VARCHAR(100), 
    "location" VARCHAR(100), 
    "description" TEXT, 
    notes TEXT, 
    technologies TEXT[], 
    currency_code CHAR(3) DEFAULT 'BRL', 
    salary_period salary_period_enum DEFAULT 'monthly',
    offered_salary_min NUMERIC(12, 2), 
    offered_salary_max NUMERIC(12, 2), 
    expected_salary_min NUMERIC(12, 2), 
    expected_salary_max NUMERIC(12, 2), 
    job_posting_url VARCHAR(2048), 
    source_platform VARCHAR(100), 
    applied_at DATE, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    "status" status_enum DEFAULT 'saved' NOT NULL, 
    custom_status VARCHAR(50),

    CONSTRAINT pk_application PRIMARY KEY (id), 
    CONSTRAINT fk_application_users FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT fk_application_resume FOREIGN KEY(resume_id) REFERENCES resume (id) ON DELETE SET NULL,
    CONSTRAINT chk_application_expected_salary CHECK ((expected_salary_min IS NULL OR expected_salary_min >= 0) AND (expected_salary_max IS NULL OR expected_salary_max >= 0) AND (expected_salary_min IS NULL OR expected_salary_max IS NULL OR expected_salary_min <= expected_salary_max)), 
    CONSTRAINT chk_application_offered_salary CHECK ((offered_salary_min IS NULL OR offered_salary_min >= 0) AND (offered_salary_max IS NULL OR offered_salary_max >= 0) AND (offered_salary_min IS NULL OR offered_salary_max IS NULL OR offered_salary_min <= offered_salary_max)) 
);


CREATE INDEX ix_application_user_id_created_at ON application (user_id, created_at DESC);
CREATE INDEX ix_resume_user_id ON resume (user_id);
CREATE INDEX ix_application_resume_id ON application (resume_id);


CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $func$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$func$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER trg_application_updated_at
BEFORE UPDATE ON application
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();


CREATE OR REPLACE TRIGGER trg_users_updated_at
BEFORE UPDATE ON users
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();