# Anproba AI B2B SaaS Dashboard - Database Setup Guide

This document provides step-by-step instructions for setting up the database schema in Supabase for the Anproba AI B2B SaaS Dashboard.

## Overview

The B2B dashboard requires several database tables to manage multi-tenant data, authentication, and usage tracking. All tables must be created in your Supabase project dashboard.

## Required Tables

### 1. tenants

Stores information about each fashion brand using the platform.

```sql
CREATE TABLE tenants (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  brand_name TEXT NOT NULL,
  plan_type TEXT DEFAULT 'starter' CHECK (plan_type IN ('starter', 'professional', 'enterprise')),
  active BOOLEAN DEFAULT true,
  created_at TIMESTAMPTZ DEFAULT now()
);
```

### 2. users

Extends Supabase Auth users with tenant and role information.

```sql
CREATE TABLE users (
  id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  tenant_id UUID REFERENCES tenants(id) ON DELETE CASCADE,
  role TEXT NOT NULL CHECK (role IN ('super_admin', 'brand_admin', 'brand_user')),
  email TEXT NOT NULL,
  full_name TEXT,
  created_at TIMESTAMPTZ DEFAULT now()
);
```

### 3. garments

Stores fashion products uploaded by brands.

```sql
CREATE TABLE garments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  category TEXT NOT NULL CHECK (category IN ('top', 'dress', 'outerwear', 'pants', 'skirt', 'accessories')),
  image_url TEXT NOT NULL,
  status TEXT DEFAULT 'active' CHECK (status IN ('active', 'archived')),
  created_at TIMESTAMPTZ DEFAULT now(),
  updated_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX idx_garments_tenant ON garments(tenant_id);
CREATE INDEX idx_garments_status ON garments(status);
```

### 4. try_on_jobs

Tracks virtual try-on processing jobs.

```sql
CREATE TABLE try_on_jobs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  garment_id UUID REFERENCES garments(id) ON DELETE SET NULL,
  user_photo_url TEXT NOT NULL,
  result_image_url TEXT,
  status TEXT DEFAULT 'pending' CHECK (status IN ('pending', 'processing', 'completed', 'failed')),
  failure_reason TEXT,
  latency_ms INTEGER,
  created_at TIMESTAMPTZ DEFAULT now(),
  completed_at TIMESTAMPTZ
);

CREATE INDEX idx_jobs_tenant ON try_on_jobs(tenant_id);
CREATE INDEX idx_jobs_status ON try_on_jobs(status);
CREATE INDEX idx_jobs_created ON try_on_jobs(created_at DESC);
```

### 5. api_keys

Manages API keys for programmatic access.

```sql
CREATE TABLE api_keys (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  key_hash TEXT NOT NULL UNIQUE,
  key_prefix TEXT NOT NULL,
  name TEXT,
  active BOOLEAN DEFAULT true,
  created_at TIMESTAMPTZ DEFAULT now(),
  last_used_at TIMESTAMPTZ
);

CREATE INDEX idx_api_keys_tenant ON api_keys(tenant_id);
CREATE INDEX idx_api_keys_hash ON api_keys(key_hash);
```

### 6. usage_logs

Tracks usage and costs for billing purposes.

```sql
CREATE TABLE usage_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  job_id UUID REFERENCES try_on_jobs(id) ON DELETE SET NULL,
  inference_cost_estimate NUMERIC(10,4),
  timestamp TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX idx_usage_tenant ON usage_logs(tenant_id);
CREATE INDEX idx_usage_timestamp ON usage_logs(timestamp DESC);
```

### 7. team_invites

Manages team member invitations.

```sql
CREATE TABLE team_invites (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  email TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('brand_admin', 'brand_user')),
  invited_by UUID REFERENCES users(id) ON DELETE SET NULL,
  status TEXT DEFAULT 'pending' CHECK (status IN ('pending', 'accepted', 'expired')),
  created_at TIMESTAMPTZ DEFAULT now(),
  expires_at TIMESTAMPTZ
);

CREATE INDEX idx_invites_tenant ON team_invites(tenant_id);
CREATE INDEX idx_invites_email ON team_invites(email);
```

## Row Level Security (RLS) Policies

Enable RLS on all tables and create the following policies:

### Enable RLS

```sql
ALTER TABLE tenants ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE garments ENABLE ROW LEVEL SECURITY;
ALTER TABLE try_on_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE api_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE usage_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE team_invites ENABLE ROW LEVEL SECURITY;
```

### Policy Examples

For each table (except `users`), create policies similar to:

```sql
-- SELECT policy for garments
CREATE POLICY "Tenants can view their own garments"
ON garments FOR SELECT
USING (
  tenant_id = (SELECT tenant_id FROM users WHERE id = auth.uid())
  OR
  (SELECT role FROM users WHERE id = auth.uid()) = 'super_admin'
);

-- INSERT policy for garments
CREATE POLICY "Tenants can create garments"
ON garments FOR INSERT
WITH CHECK (
  tenant_id = (SELECT tenant_id FROM users WHERE id = auth.uid())
);

-- UPDATE policy for garments
CREATE POLICY "Tenants can update their garments"
ON garments FOR UPDATE
USING (
  tenant_id = (SELECT tenant_id FROM users WHERE id = auth.uid())
  OR
  (SELECT role FROM users WHERE id = auth.uid()) = 'super_admin'
);

-- DELETE policy for garments
CREATE POLICY "Brand admins can delete garments"
ON garments FOR DELETE
USING (
  tenant_id = (SELECT tenant_id FROM users WHERE id = auth.uid())
  AND (SELECT role FROM users WHERE id = auth.uid()) IN ('brand_admin', 'super_admin')
);
```

Apply similar policies to all other tables, ensuring:
- Regular users can only access their tenant's data
- Super admins can access all data
- Brand admins have additional permissions for team management

## Helper Functions

Create a function to get user context:

```sql
CREATE OR REPLACE FUNCTION get_user_tenant_id()
RETURNS UUID AS $$
  SELECT tenant_id FROM users WHERE id = auth.uid();
$$ LANGUAGE SQL SECURITY DEFINER;
```

## Initial Data

Create a super admin user and test tenant:

```sql
-- Insert test tenant
INSERT INTO tenants (brand_name, plan_type)
VALUES ('Test Fashion Brand', 'professional');

-- After creating a user via Supabase Auth, add them to users table:
INSERT INTO users (id, tenant_id, role, email, full_name)
VALUES (
  '[AUTH_USER_ID]',
  (SELECT id FROM tenants WHERE brand_name = 'Test Fashion Brand'),
  'brand_admin',
  'admin@testbrand.com',
  'Test Admin'
);

-- Create a super admin (optional)
INSERT INTO users (id, tenant_id, role, email, full_name)
VALUES (
  '[SUPER_ADMIN_AUTH_USER_ID]',
  NULL,
  'super_admin',
  'admin@comify.ai',
  'Super Admin'
);
```

## Verification

After setup, verify the schema:

```sql
-- Check all tables exist
SELECT table_name 
FROM information_schema.tables 
WHERE table_schema = 'public' 
AND table_type = 'BASE TABLE';

-- Check RLS is enabled
SELECT tablename, rowsecurity 
FROM pg_tables 
WHERE schemaname = 'public';

-- Check policies exist
SELECT tablename, policyname 
FROM pg_policies 
WHERE schemaname = 'public';
```

## Storage Buckets

The server automatically creates these buckets on startup:
- `make-7c57d885-tryon-photos` - For user photos
- `make-7c57d885-garments` - For garment images

No manual setup required for storage.

## Next Steps

1. Create all tables in your Supabase SQL Editor
2. Enable RLS on all tables
3. Create RLS policies for each table
4. Insert initial test data
5. Test the dashboard by logging in with a test user
6. Access brand dashboard at: `/brand/dashboard`
7. Access admin panel at: `/admin/tenants` (super admin only)

## Troubleshooting

**Issue**: "Unauthorized" errors when accessing dashboard
**Solution**: Ensure the user exists in the `users` table with correct `tenant_id` and `role`

**Issue**: Cannot see any data in dashboard
**Solution**: Check RLS policies are correctly configured and the user's tenant_id matches data

**Issue**: API calls failing
**Solution**: Verify JWT token is being sent in Authorization header

## Security Notes

- Never expose the `SUPABASE_SERVICE_ROLE_KEY` in frontend code
- API keys are stored as hashed values, never plain text
- RLS policies ensure multi-tenant data isolation
- All sensitive operations require authentication
- Super admin role has elevated permissions - use sparingly

## Support

For issues or questions, refer to:
- Supabase Documentation: https://supabase.com/docs
- Anproba AI Technical Documentation
