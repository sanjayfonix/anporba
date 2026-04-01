# 🚀 Anproba AI B2B Dashboard - Quick Start

## ⚡ 5-Minute Setup

### Step 1: Database Setup (2 minutes)

Open Supabase SQL Editor and run these two files in order:

```bash
1. Run: /supabase/migrations/01_complete_schema.sql
   ✅ Creates 7 tables
   ✅ Creates 49 RLS policies
   ✅ Creates helper functions

2. Run: /supabase/migrations/02_bootstrap_flow.sql
   ✅ Creates bootstrap functions
   ✅ Creates user management tools
```

### Step 2: Create Super Admin (1 minute)

```sql
-- First create auth user in Supabase Auth Dashboard
-- Then run this (replace UUID with your auth.users ID):

SELECT bootstrap_create_super_admin(
  'YOUR-AUTH-USER-UUID-HERE'::UUID,
  'admin@comify.ai',
  'Super Admin'
);
```

### Step 3: Create Test Tenant (1 minute)

```sql
-- Create another auth user in Supabase Auth Dashboard
-- Then run this (replace UUID):

SELECT * FROM bootstrap_create_tenant_with_admin(
  'YOUR-AUTH-USER-UUID-HERE'::UUID,
  'My Fashion Brand',
  'admin@mybrand.com',
  'Brand Admin',
  'professional'
);
```

### Step 4: Login & Access (1 minute)

1. Login at `/login` with your credentials
2. **Brand Admin** → Go to `/brand/dashboard`
3. **Super Admin** → Go to `/admin/tenants`

---

## 📍 Routes Overview

### Brand Dashboard (`/brand/*`)
- `/brand/dashboard` - Overview & stats
- `/brand/garments` - Product catalog
- `/brand/jobs` - Try-on jobs monitor
- `/brand/api-keys` - API key management
- `/brand/team` - Team members
- `/brand/analytics` - Usage charts
- `/brand/settings` - Account settings

### Admin Panel (`/admin/*`)
- `/admin/tenants` - All fashion brands
- `/admin/jobs` - All try-on jobs
- `/admin/health` - System health
- `/admin/billing` - Revenue & usage

---

## 🔐 User Roles

| Role | Access | Can Do |
|------|--------|--------|
| **Super Admin** | Everything | View/manage all tenants, system admin |
| **Brand Admin** | Own tenant | Full control of their brand, manage team |
| **Brand User** | Own tenant | View-only access to brand data |

---

## 🧪 Test Your Setup

### Verify Database

```sql
-- Should return 7 tables
SELECT COUNT(*) FROM information_schema.tables 
WHERE table_schema = 'public';

-- Should return your super admin
SELECT * FROM users WHERE role = 'super_admin';

-- Should return your test tenant
SELECT * FROM tenants;
```

### Verify Functions

```sql
-- Should work without errors
SELECT current_user_id();
SELECT is_super_admin();

-- Should return user info
SELECT * FROM get_user_info('YOUR-USER-UUID'::UUID);
```

### Verify RLS

```sql
-- Should return 49 policies
SELECT COUNT(*) FROM pg_policies WHERE schemaname = 'public';
```

---

## 📊 Sample Data (Optional)

### Add Test Garments

```sql
INSERT INTO garments (tenant_id, name, category, image_url)
VALUES 
  ((SELECT id FROM tenants LIMIT 1), 'Black Jacket', 'outerwear', 'https://via.placeholder.com/300'),
  ((SELECT id FROM tenants LIMIT 1), 'Summer Dress', 'dress', 'https://via.placeholder.com/300'),
  ((SELECT id FROM tenants LIMIT 1), 'White T-Shirt', 'top', 'https://via.placeholder.com/300');
```

### Add Test Jobs

```sql
INSERT INTO try_on_jobs (tenant_id, garment_id, user_photo_url, status, latency_ms)
SELECT 
  t.id,
  g.id,
  'https://via.placeholder.com/300',
  'completed',
  2500
FROM tenants t
CROSS JOIN garments g
LIMIT 5;
```

---

## 🛠️ Common Commands

### Create New Brand User

```sql
-- After creating auth user in Supabase Auth
SELECT bootstrap_add_user_to_tenant(
  'AUTH-USER-UUID'::UUID,
  'TENANT-UUID'::UUID,
  'brand_user',
  'user@email.com',
  'User Name'
);
```

### Check User Info

```sql
SELECT * FROM get_user_info('USER-UUID'::UUID);
```

### Cleanup Expired Invites

```sql
SELECT cleanup_expired_invites();
```

---

## 🐛 Troubleshooting

### "Unauthorized" Error
**Fix:** User doesn't exist in `users` table. Run bootstrap function.

### Can't See Data
**Fix:** Check `tenant_id` matches. Run `SELECT * FROM get_user_info('...'::UUID);`

### RLS Error
**Fix:** Verify all policies created: `SELECT COUNT(*) FROM pg_policies;`

### Functions Missing
**Fix:** Re-run `02_bootstrap_flow.sql`

---

## 📚 Full Documentation

- **Complete Setup** → `SETUP_GUIDE.md`
- **All Features** → `B2B_DASHBOARD_README.md`
- **RLS Policies** → `RLS_POLICIES_REFERENCE.md`
- **Database Schema** → `DATABASE_SETUP.md`
- **Full Summary** → `COMPLETE_IMPLEMENTATION_SUMMARY.md`

---

## ✅ Success Checklist

After setup, you should be able to:

- [x] Login as super admin
- [x] Access admin panel at `/admin/tenants`
- [x] See tenant in the list
- [x] Login as brand admin
- [x] Access brand dashboard at `/brand/dashboard`
- [x] View garments, jobs, analytics
- [x] Cannot access admin panel as brand admin
- [x] RLS prevents cross-tenant data access

---

## 🎯 Next Steps

1. **Customize:** Update branding, colors, logos
2. **Integrate:** Connect real VTO processing engine
3. **Deploy:** Push to production with environment variables
4. **Monitor:** Set up logging and alerts
5. **Scale:** Add more tenants and users

---

**That's it! Your B2B SaaS dashboard is ready.** 🚀

For detailed setup instructions, see `SETUP_GUIDE.md`
