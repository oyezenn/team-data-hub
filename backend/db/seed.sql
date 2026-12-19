-- Team Data Hub Seed Data
-- PostgreSQL 16

-- Insert organisations
INSERT INTO organisations (id, name, created_at) VALUES
    ('11111111-1111-1111-1111-111111111111', 'Acme Corp', '2024-01-15 10:00:00+00'),
    ('22222222-2222-2222-2222-222222222222', 'Globex Inc', '2024-02-20 10:00:00+00');

-- Insert teams
INSERT INTO teams (id, org_id, name, tracked_repo, tracked_package, tracked_keyword) VALUES
    ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', '11111111-1111-1111-1111-111111111111', 'Backend Team', 'fastapi/fastapi', 'fastapi', 'FastAPI'),
    ('bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb', '11111111-1111-1111-1111-111111111111', 'Frontend Team', 'vercel/next.js', 'next', 'Next.js'),
    ('cccccccc-cccc-cccc-cccc-cccccccccccc', '22222222-2222-2222-2222-222222222222', 'Data Team', 'pydantic/pydantic', 'pydantic', 'Pydantic');

-- Insert users (passwords would be handled by auth system, these are demo accounts)
INSERT INTO users (id, email, full_name, role, org_id, team_id, created_at) VALUES
    ('ffffffff-ffff-ffff-ffff-ffffffffffff', 'admin@demo.local', 'Admin User', 'Admin', '11111111-1111-1111-1111-111111111111', 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', '2024-01-15 10:00:00+00'),
    ('eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee', 'manager@demo.local', 'Manager User', 'Manager', '11111111-1111-1111-1111-111111111111', 'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb', '2024-01-15 10:00:00+00'),
    ('dddddddd-dddd-dddd-dddd-dddddddddddd', 'member@demo.local', 'Member User', 'Member', '22222222-2222-2222-2222-222222222222', 'cccccccc-cccc-cccc-cccc-cccccccccccc', '2024-02-20 10:00:00+00');