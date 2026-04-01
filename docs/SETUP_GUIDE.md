# Anproba AI B2B SaaS Dashboard - Complete Setup Guide

## 📋 Prerequisites

Before starting, ensure you have:
- A Supabase project created
- Access to your Supabase SQL Editor
- Your Supabase project URL and keys
- Basic understanding of SQL and PostgreSQL

## 🚀 Step-by-Step Setup

### Step 1: Run the Complete Schema Migration

1. Open your Supabase project dashboard
2. Navigate to **SQL Editor**
3. Create a new query
4. Copy and paste the entire contents of `/supabase/migrations/01_complete_schema.sql`
5. Click **Run**

**Expected Output:**
```
Success. No rows returned
```

**What This Does:**
- ✅ Creates all 7 tables (tenants, users, garments, try_on_jobs, api_keys, usage_logs, team_invites)
- ✅ Creates all indexes for query optimization
- ✅ Creates helper functions (current_tenant_id, current_role, is_super_admin, etc.)
- ✅ Creates update triggers for timestamps
- ✅ Enables RLS on all tables
- ✅ Creates comprehensive RLS policies for every table
- ✅ Grants necessary permissions

### Step 2: Run the Bootstrap Flow Script

1. In SQL Editor, create a new query
2. Copy and paste the entire contents of `/supabase/migrations/02_bootstrap_flow.sql`
3. Click **Run**

**Expected Output:**
```
Success. No rows returned
```

**What This Does:**
- ✅ Creates bootstrap functions for user creation
- ✅ Creates tenant onboarding functions
- ✅ Creates invite acceptance functions
- ✅ Creates cleanup utilities

### Step 3: Verify Schema Setup

Run this verification query in SQL Editor:

```sql
-- Check all tables exist
SELECT table_name 
FROM information_schema.tables 
WHERE table_schema = 'public' 
AND table_type = 'BASE TABLE'
ORDER BY table_name;
```

**Expected Output (7 tables):**
```
api_keys
garments
team_invites
tenants
try_on_jobs
usage_logs
users
```

### Step 4: Verify RLS is Enabled

```sql
-- Check RLS is enabled on all tables
SELECT 
  schemaname,
  tablename,
  rowsecurity as rls_enabled
FROM pg_tables 
WHERE schemaname = 'public'
ORDER BY tablename;
```

**Expected Output:**
All tables should have `rls_enabled = true`

### Step 5: Verify Helper Functions

```sql
-- List all custom functions
SELECT 
  routine_name,
  routine_type
FROM information_schema.routines
WHERE routine_schema = 'public'
  AND routine_name LIKE '%current%' 
  OR routine_name LIKE '%bootstrap%'
  OR routine_name LIKE '%is_%'
ORDER BY routine_name;
```

**Expected Functions:**
- `bootstrap_accept_invite_and_create_user`
- `bootstrap_add_user_to_tenant`
- `bootstrap_create_super_admin`
- `bootstrap_create_tenant_with_admin`
- `can_access_tenant`
- `cleanup_expired_invites`
- `current_role`
- `current_tenant_id`
- `current_user_id`
- `get_user_info`
- `handle_new_user_signup`
- `is_brand_admin`
- `is_super_admin`
- `update_updated_at_column`

## 👤 Creating Your First Users

### Option A: Create Super Admin (Recommended First Step)

**Step 1:** Create an auth user in Supabase Auth

1. Go to **Authentication** → **Users** in Supabase Dashboard
2. Click **Add User** → **Create new user**
3. Enter email: `admin@comify.ai` (or your preferred admin email)
4. Set a strong password
5. Click **Create user**
6. **Copy the User ID** (UUID) from the users table

**Step 2:** Make this user a super admin

```sql
-- Run this in SQL Editor, replacing the UUID with your auth user ID
SELECT bootstrap_create_super_admin(
  '00000000-0000-0000-0000-000000000000'::UUID,  -- Replace with your auth.users ID
  'admin@comify.ai',
  'Super Admin'
);
```

**Expected Output:**
```
NOTICE: Super admin created successfully with ID: [your-uuid]
```

**Step 3:** Verify super admin creation

```sql
SELECT * FROM get_user_info('[your-user-id]'::UUID);
```

**Expected Output:**
```
user_id   | email              | role         | tenant_id | tenant_name | is_active
----------|--------------------|--------------|-----------|--------------|-----------
[uuid]    | admin@comify.ai   | super_admin  | NULL      | NULL        | true
```

### Option B: Create Tenant with Brand Admin

**Step 1:** Create an auth user (same as above)

**Step 2:** Create tenant and brand admin together

```sql
-- Run this, replacing the UUID with your auth user ID
SELECT * FROM bootstrap_create_tenant_with_admin(
  '00000000-0000-0000-0000-000000000000'::UUID,  -- Replace with auth.users ID
  'Test Fashion Brand',                           -- Brand name
  'admin@testbrand.com',                         -- Admin email
  'Test Admin',                                  -- Admin name
  'professional'                                 -- Plan: starter, professional, or enterprise
);
```

**Expected Output:**
```
NOTICE: Tenant created: Test Fashion Brand (ID: [tenant-uuid])
NOTICE: Brand admin created: Test Admin (ID: [user-uuid])

tenant_id                            | user_id
-------------------------------------|--------------------------------------
[tenant-uuid]                        | [user-uuid]
```

**Step 3:** Verify tenant and admin creation

```sql
-- Check tenant
SELECT * FROM tenants;

-- Check user
SELECT * FROM get_user_info('[your-user-id]'::UUID);
```

### Option C: Add User to Existing Tenant

**Use Case:** Adding team members to an existing brand

```sql
-- First create the auth user in Supabase Auth Dashboard
-- Then run this:

SELECT bootstrap_add_user_to_tenant(
  '[auth-user-id]'::UUID,           -- New user's auth.users ID
  '[tenant-id]'::UUID,              -- Existing tenant ID
  'brand_user',                     -- Role: brand_admin or brand_user
  'user@testbrand.com',             -- User email
  'Team Member Name'                -- User full name
);
```

## 🔐 Testing Authentication and Access

### Test 1: Login as Super Admin

1. Navigate to your app at `/login`
2. Login with your super admin credentials
3. After login, verify token is stored:

```javascript
// Open browser console
console.log(localStorage.getItem('comify_token'));
```

4. Navigate to `/admin/tenants`
5. You should see all tenants (or empty list if none created yet)

### Test 2: Login as Brand Admin

1. Navigate to `/login`
2. Login with brand admin credentials
3. Navigate to `/brand/dashboard`
4. You should see the dashboard overview
5. Try navigating to `/admin/tenants` - you should be blocked

### Test 3: Test RLS Policies

Run these queries while impersonating different users:

```sql
-- As Super Admin: Should see all tenants
SET LOCAL role TO authenticated;
SET LOCAL request.jwt.claims TO '{"sub": "[super-admin-uuid]"}';
SELECT * FROM tenants;

-- As Brand Admin: Should see only their tenant
SET LOCAL role TO authenticated;
SET LOCAL request.jwt.claims TO '{"sub": "[brand-admin-uuid]"}';
SELECT * FROM tenants;
```

## 📊 Populate Test Data

### Create Sample Tenants

```sql
-- Create multiple test tenants (run as super admin)
INSERT INTO tenants (brand_name, plan_type, active)
VALUES 
  ('Luxury Fashion Co', 'enterprise', true),
  ('Urban Streetwear', 'professional', true),
  ('Eco Clothing Brand', 'starter', true),
  ('Kids Fashion Store', 'professional', true);
```

### Create Sample Garments

```sql
-- Get your tenant_id first
SELECT id FROM tenants WHERE brand_name = 'Test Fashion Brand';

-- Insert sample garments (replace [tenant-id])
INSERT INTO garments (tenant_id, name, category, image_url, status)
VALUES 
  ('[tenant-id]'::UUID, 'Black Leather Jacket', 'outerwear', 'https://example.com/jacket.jpg', 'active'),
  ('[tenant-id]'::UUID, 'Summer Floral Dress', 'dress', 'https://example.com/dress.jpg', 'active'),
  ('[tenant-id]'::UUID, 'Classic White T-Shirt', 'top', 'https://example.com/tshirt.jpg', 'active'),
  ('[tenant-id]'::UUID, 'Blue Denim Jeans', 'pants', 'https://example.com/jeans.jpg', 'active');
```

### Create Sample Try-On Jobs

```sql
-- Create test jobs (replace [tenant-id] and [garment-id])
INSERT INTO try_on_jobs (tenant_id, garment_id, user_photo_url, status, latency_ms)
VALUES 
  ('[tenant-id]'::UUID, '[garment-id]'::UUID, 'https://example.com/user1.jpg', 'completed', 2500),
  ('[tenant-id]'::UUID, '[garment-id]'::UUID, 'https://example.com/user2.jpg', 'completed', 2100),
  ('[tenant-id]'::UUID, '[garment-id]'::UUID, 'https://example.com/user3.jpg', 'failed', 1800);

-- Add usage logs for completed jobs
INSERT INTO usage_logs (tenant_id, job_id, inference_cost_estimate)
SELECT 
  tenant_id,
  id,
  0.05
FROM try_on_jobs
WHERE status = 'completed';
```

## 🧪 Testing the Dashboard

### Test Brand Dashboard Features

**1. Dashboard Overview** (`/brand/dashboard`)
- ✅ Should show statistics
- ✅ Should display recent jobs
- ✅ Metrics should update when you refresh

**2. Garments** (`/brand/garments`)
- ✅ Can view garment list
- ✅ Can search garments
- ✅ Can upload new garment (requires storage bucket)
- ✅ Can archive garment

**3. Jobs** (`/brand/jobs`)
- ✅ Can view all jobs
- ✅ Auto-refreshes every 5 seconds
- ✅ Can view completed job results
- ✅ Shows failure reasons for failed jobs

**4. API Keys** (`/brand/api-keys`)
- ✅ Can generate new API key
- ✅ Key shown only once
- ✅ Can revoke keys
- ✅ Can copy key to clipboard

**5. Team** (`/brand/team`)
- ✅ Can view team members
- ✅ Brand admin can invite users
- ✅ Brand admin can remove users
- ✅ Brand user cannot access this page

**6. Analytics** (`/brand/analytics`)
- ✅ Shows 30-day charts
- ✅ Displays success/failure ratio
- ✅ Shows latency trends
- ✅ Displays cost estimates

### Test Admin Panel Features

**1. Tenants** (`/admin/tenants`)
- ✅ Can view all tenants
- ✅ Can enable/disable tenants
- ✅ Can change plan types
- ✅ Shows usage stats per tenant

**2. All Jobs** (`/admin/jobs`)
- ✅ Can view jobs across all tenants
- ✅ Can filter by tenant
- ✅ Can retry failed jobs
- ✅ Shows error details

**3. System Health** (`/admin/health`)
- ✅ Shows real-time metrics
- ✅ Auto-refreshes every 10 seconds
- ✅ Displays system status

**4. Billing** (`/admin/billing`)
- ✅ Shows total revenue
- ✅ Shows per-tenant breakdown
- ✅ Displays job counts and costs

## 🔧 Troubleshooting

### Issue: "Unauthorized" when accessing dashboard

**Cause:** User not in `users` table or JWT token invalid

**Solution:**
```sql
-- Check if user exists
SELECT * FROM users WHERE email = '[your-email]';

-- If not exists, create user with bootstrap function
```

### Issue: Cannot see any data in dashboard

**Cause:** RLS blocking access or user has no tenant_id

**Solution:**
```sql
-- Check user's tenant assignment
SELECT * FROM get_user_info('[user-id]'::UUID);

-- Verify user has tenant_id (unless super_admin)
-- Verify tenant is active
```

### Issue: "Function does not exist" error

**Cause:** Bootstrap functions not created

**Solution:**
Run the `02_bootstrap_flow.sql` script again

### Issue: Cannot upload garment images

**Cause:** Storage bucket doesn't exist

**Solution:**
The server creates buckets automatically on startup. Ensure:
1. Edge functions are deployed
2. Server has SUPABASE_SERVICE_ROLE_KEY
3. Restart the edge function if needed

### Issue: Jobs stuck in "pending" status

**Cause:** Background processing is simulated

**Solution:**
This is expected behavior in the demo. The backend simulates processing with a timeout. In production, connect to a real VTO processing service.

## 📝 Post-Setup Checklist

After completing setup, verify:

- [ ] All 7 tables exist in database
- [ ] RLS enabled on all tables
- [ ] All helper functions created
- [ ] Super admin account created and accessible
- [ ] At least one test tenant created
- [ ] Test brand admin can login
- [ ] Brand dashboard accessible at `/brand/dashboard`
- [ ] Admin panel accessible at `/admin/tenants`
- [ ] Sample data populated for testing
- [ ] All dashboard pages load without errors
- [ ] API endpoints returning data correctly
- [ ] RLS policies enforcing correct access control

## 🎯 Next Steps

1. **Configure Storage:**
   - The server auto-creates buckets, but verify they exist
   - Set up storage policies if needed for direct client uploads

2. **Set Up Email Notifications:**
   - Configure SMTP in Supabase for team invites
   - Customize email templates

3. **Connect VTO Processing:**
   - Replace simulated job processing with real AI engine
   - Set up webhook callbacks for job status updates

4. **Production Hardening:**
   - Review and test all RLS policies
   - Set up database backups
   - Configure monitoring and alerts
   - Add rate limiting
   - Review security best practices

5. **Customize Branding:**
   - Update logo references
   - Customize color scheme if needed
   - Add custom domain

## 📚 Additional Resources

- **DATABASE_SETUP.md** - Detailed schema documentation
- **B2B_DASHBOARD_README.md** - Complete feature documentation
- **Supabase Docs** - https://supabase.com/docs
- **RLS Guide** - https://supabase.com/docs/guides/auth/row-level-security

## 🆘 Support

If you encounter issues:

1. Check the troubleshooting section above
2. Verify all migration scripts ran successfully
3. Check Supabase logs for errors
4. Review RLS policies with the helper functions
5. Contact technical support with error details

---

**Setup Complete!** 🎉

Your Anproba AI B2B SaaS Dashboard is now ready for use. Navigate to `/brand/dashboard` to get started!
