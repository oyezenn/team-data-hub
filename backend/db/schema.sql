-- Team Data Hub Database Schema
-- PostgreSQL 16

-- Organisations table
CREATE TABLE organisations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Teams table
CREATE TABLE teams (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organisations(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    tracked_repo VARCHAR(255),
    tracked_package VARCHAR(255),
    tracked_keyword VARCHAR(255)
);

-- Users table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) NOT NULL UNIQUE,
    full_name VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('Admin', 'Manager', 'Member')),
    org_id UUID NOT NULL REFERENCES organisations(id) ON DELETE CASCADE,
    team_id UUID REFERENCES teams(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Raw ingestions table
CREATE TABLE raw_ingestions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    provider VARCHAR(50) NOT NULL,
    team_id UUID NOT NULL REFERENCES teams(id) ON DELETE CASCADE,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    status VARCHAR(20) NOT NULL,
    raw_payload JSONB NOT NULL
);

-- Processed items table
CREATE TABLE processed_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    raw_id UUID NOT NULL REFERENCES raw_ingestions(id) ON DELETE CASCADE,
    org_id UUID NOT NULL REFERENCES organisations(id) ON DELETE CASCADE,
    team_id UUID NOT NULL REFERENCES teams(id) ON DELETE CASCADE,
    provider VARCHAR(50) NOT NULL,
    metric_type VARCHAR(50) NOT NULL,
    title VARCHAR(500) NOT NULL,
    numeric_value NUMERIC,
    source_url TEXT,
    recorded_at TIMESTAMPTZ NOT NULL
);

-- Composite indexes
CREATE INDEX idx_processed_items_org_team_recorded
    ON processed_items (org_id, team_id, recorded_at DESC);

CREATE INDEX idx_raw_ingestions_team_provider_fetched
    ON raw_ingestions (team_id, provider, fetched_at DESC);