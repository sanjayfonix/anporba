# RLS Policies Reference Guide

## Quick Reference for All Row Level Security Policies

This document provides a complete overview of all RLS policies implemented in the Anproba AI B2B SaaS platform.

---

## 🔐 Security Model Overview

### User Roles
1. **Super Admin** - Full platform access, can view/modify all data
2. **Brand Admin** - Full access to their tenant, can manage team
3. **Brand User** - Read-only access to their tenant

### Helper Functions
```sql
current_user_id()      -- Returns auth.uid()
current_tenant_id()    -- Returns user's tenant_id
current_role()         -- Returns user's role
is_super_admin()       -- Returns true if super_admin
is_brand_admin()       -- Returns true if brand_admin or super_admin
can_access_tenant(id)  -- Returns true if user can access tenant
```

---

## 📊 Table: `tenants`

### SELECT Policies
| Policy Name | Who Can Access | Condition |
|------------|----------------|-----------|
| Super admins can view all | Super Admin | `is_super_admin()` |
| Users can view their own tenant | All Users | `id = current_tenant_id()` |

### INSERT Policies
| Policy Name | Who Can Create | Condition |
|------------|----------------|-----------|
| Super admins can create | Super Admin | `is_super_admin()` |

### UPDATE Policies
| Policy Name | Who Can Update | Condition |
|------------|----------------|-----------|
| Super admins can update | Super Admin | `is_super_admin()` |

### DELETE Policies
| Policy Name | Who Can Delete | Condition |
|------------|----------------|-----------|
| Super admins can delete | Super Admin | `is_super_admin()` |

**Summary:** Only super admins can create/update/delete tenants. All users can view their own tenant.

---

## 👥 Table: `users`

### SELECT Policies
| Policy Name | Who Can Access | Condition |
|------------|----------------|-----------|
| Super admins can view all | Super Admin | `is_super_admin()` |
| Users can view their tenant members | Tenant Users | `tenant_id = current_tenant_id()` |
| Users can view themselves | Self | `id = auth.uid()` |

### INSERT Policies
| Policy Name | Who Can Create | Condition |
|------------|----------------|-----------|
| Super admins can create users | Super Admin | `is_super_admin()` |
| Brand admins can create users in their tenant | Brand Admin | `is_brand_admin() AND tenant_id = current_tenant_id() AND role IN ('brand_admin', 'brand_user')` |

### UPDATE Policies
| Policy Name | Who Can Update | Condition |
|------------|----------------|-----------|
| Users can update themselves | Self | `id = auth.uid() AND tenant_id = current_tenant_id() AND role = old.role` |
| Brand admins can update their tenant users | Brand Admin | `is_brand_admin() AND tenant_id = current_tenant_id() AND id != auth.uid()` |
| Super admins can update any user | Super Admin | `is_super_admin()` |

### DELETE Policies
| Policy Name | Who Can Delete | Condition |
|------------|----------------|-----------|
| Brand admins can delete their tenant users | Brand Admin | `is_brand_admin() AND tenant_id = current_tenant_id() AND id != auth.uid() AND role != 'super_admin'` |
| Super admins can delete any user | Super Admin | `is_super_admin()` |

**Summary:** Super admins have full access. Brand admins can manage their team but not themselves or super admins. Users can view teammates and update their own profile.

---

## 👕 Table: `garments`

### SELECT Policies
| Policy Name | Who Can Access | Condition |
|------------|----------------|-----------|
| Users can view their tenant garments | Tenant Users | `can_access_tenant(tenant_id)` |
| Super admins can view all | Super Admin | `is_super_admin()` |

### INSERT Policies
| Policy Name | Who Can Create | Condition |
|------------|----------------|-----------|
| Users can create in their tenant | Tenant Users | `tenant_id = current_tenant_id()` |

### UPDATE Policies
| Policy Name | Who Can Update | Condition |
|------------|----------------|-----------|
| Users can update their tenant garments | Tenant Users | `can_access_tenant(tenant_id)` |
| Super admins can update all | Super Admin | `is_super_admin()` |

### DELETE Policies
| Policy Name | Who Can Delete | Condition |
|------------|----------------|-----------|
| Brand admins can delete their tenant garments | Brand Admin | `is_brand_admin() AND tenant_id = current_tenant_id()` |
| Super admins can delete all | Super Admin | `is_super_admin()` |

**Summary:** All tenant users can view and create garments. Only brand admins and super admins can delete.

---

## ⚡ Table: `try_on_jobs`

### SELECT Policies
| Policy Name | Who Can Access | Condition |
|------------|----------------|-----------|
| Users can view their tenant jobs | Tenant Users | `can_access_tenant(tenant_id)` |
| Super admins can view all | Super Admin | `is_super_admin()` |

### INSERT Policies
| Policy Name | Who Can Create | Condition |
|------------|----------------|-----------|
| Users can create in their tenant | Tenant Users | `tenant_id = current_tenant_id()` |

### UPDATE Policies
| Policy Name | Who Can Update | Condition |
|------------|----------------|-----------|
| System can update jobs | Tenant Users + System | `can_access_tenant(tenant_id)` |
| Super admins can update all | Super Admin | `is_super_admin()` |

### DELETE Policies
| Policy Name | Who Can Delete | Condition |
|------------|----------------|-----------|
| Brand admins can delete their tenant jobs | Brand Admin | `is_brand_admin() AND tenant_id = current_tenant_id()` |
| Super admins can delete all | Super Admin | `is_super_admin()` |

**Summary:** All tenant users can view and create jobs. System (via service role) can update job status. Only brand admins and super admins can delete.

---

## 🔑 Table: `api_keys`

### SELECT Policies
| Policy Name | Who Can Access | Condition |
|------------|----------------|-----------|
| Users can view their tenant keys | Tenant Users | `can_access_tenant(tenant_id)` |
| Super admins can view all | Super Admin | `is_super_admin()` |

### INSERT Policies
| Policy Name | Who Can Create | Condition |
|------------|----------------|-----------|
| Brand admins can create keys | Brand Admin | `is_brand_admin() AND tenant_id = current_tenant_id()` |
| Super admins can create keys | Super Admin | `is_super_admin()` |

### UPDATE Policies
| Policy Name | Who Can Update | Condition |
|------------|----------------|-----------|
| Brand admins can update their tenant keys | Brand Admin | `is_brand_admin() AND tenant_id = current_tenant_id()` |
| Super admins can update all | Super Admin | `is_super_admin()` |

### DELETE Policies
| Policy Name | Who Can Delete | Condition |
|------------|----------------|-----------|
| Brand admins can delete their tenant keys | Brand Admin | `is_brand_admin() AND tenant_id = current_tenant_id()` |
| Super admins can delete all | Super Admin | `is_super_admin()` |

**Summary:** All users can view API keys. Only brand admins and super admins can create/update/delete keys.

---

## 📈 Table: `usage_logs`

### SELECT Policies
| Policy Name | Who Can Access | Condition |
|------------|----------------|-----------|
| Users can view their tenant usage | Tenant Users | `can_access_tenant(tenant_id)` |
| Super admins can view all | Super Admin | `is_super_admin()` |

### INSERT Policies
| Policy Name | Who Can Create | Condition |
|------------|----------------|-----------|
| System can create usage logs | System/Service Role | `true` (no restriction) |

### UPDATE Policies
None - Usage logs are immutable

### DELETE Policies
| Policy Name | Who Can Delete | Condition |
|------------|----------------|-----------|
| Super admins can delete all | Super Admin | `is_super_admin()` |

**Summary:** All users can view their usage. Only system (via service role) can create logs. Only super admins can delete for cleanup.

---

## 💌 Table: `team_invites`

### SELECT Policies
| Policy Name | Who Can Access | Condition |
|------------|----------------|-----------|
| Users can view their tenant invites | Tenant Users | `can_access_tenant(tenant_id)` |
| Super admins can view all | Super Admin | `is_super_admin()` |

### INSERT Policies
| Policy Name | Who Can Create | Condition |
|------------|----------------|-----------|
| Brand admins can create invites | Brand Admin | `is_brand_admin() AND tenant_id = current_tenant_id()` |
| Super admins can create invites | Super Admin | `is_super_admin()` |

### UPDATE Policies
| Policy Name | Who Can Update | Condition |
|------------|----------------|-----------|
| Brand admins can update their tenant invites | Brand Admin | `is_brand_admin() AND tenant_id = current_tenant_id()` |
| Super admins can update all | Super Admin | `is_super_admin()` |

### DELETE Policies
| Policy Name | Who Can Delete | Condition |
|------------|----------------|-----------|
| Brand admins can delete their tenant invites | Brand Admin | `is_brand_admin() AND tenant_id = current_tenant_id()` |
| Super admins can delete all | Super Admin | `is_super_admin()` |

**Summary:** All users can view invites. Only brand admins and super admins can create/update/delete invites.

---

## 🧪 Testing RLS Policies

### Test as Super Admin

```sql
-- Set session as super admin
SET LOCAL role TO authenticated;
SET LOCAL request.jwt.claims TO '{"sub": "[super-admin-uuid]"}';

-- Should see ALL tenants
SELECT COUNT(*) FROM tenants;

-- Should see ALL jobs
SELECT COUNT(*) FROM try_on_jobs;

-- Should be able to update any tenant
UPDATE tenants SET active = false WHERE id = '[any-tenant-id]';
```

### Test as Brand Admin

```sql
-- Set session as brand admin
SET LOCAL role TO authenticated;
SET LOCAL request.jwt.claims TO '{"sub": "[brand-admin-uuid]"}';

-- Should see ONLY their tenant
SELECT COUNT(*) FROM tenants;  -- Returns 1

-- Should see ONLY their tenant's jobs
SELECT COUNT(*) FROM try_on_jobs;

-- Should NOT see other tenants' data
SELECT COUNT(*) FROM garments WHERE tenant_id != current_tenant_id();  -- Returns 0
```

### Test as Brand User

```sql
-- Set session as brand user
SET LOCAL role TO authenticated;
SET LOCAL request.jwt.claims TO '{"sub": "[brand-user-uuid]"}';

-- Can view garments
SELECT COUNT(*) FROM garments;

-- Can create jobs
INSERT INTO try_on_jobs (tenant_id, garment_id, user_photo_url)
VALUES (current_tenant_id(), '[garment-id]', 'https://example.com/photo.jpg');

-- CANNOT create API keys (will fail)
INSERT INTO api_keys (tenant_id, key_hash, key_prefix)
VALUES (current_tenant_id(), 'hash', 'prefix');  -- ERROR: policy violation
```

---

## 🔍 Debugging RLS Issues

### Check Current User Context

```sql
-- See who you are
SELECT 
  current_user_id() as user_id,
  current_tenant_id() as tenant_id,
  current_role() as role,
  is_super_admin() as is_super_admin,
  is_brand_admin() as is_brand_admin;
```

### Check What User Can See

```sql
-- Test SELECT access
SELECT * FROM tenants;
SELECT * FROM users;
SELECT * FROM garments;

-- If empty but data exists, RLS is blocking access
```

### Bypass RLS (For Debugging Only)

```sql
-- As database owner, disable RLS temporarily
ALTER TABLE garments DISABLE ROW LEVEL SECURITY;

-- Check data exists
SELECT COUNT(*) FROM garments;

-- Re-enable RLS
ALTER TABLE garments ENABLE ROW LEVEL SECURITY;
```

### View Active Policies

```sql
-- See all policies on a table
SELECT 
  schemaname,
  tablename,
  policyname,
  permissive,
  roles,
  cmd,
  qual
FROM pg_policies
WHERE tablename = 'garments'
ORDER BY policyname;
```

---

## 📋 Policy Patterns Summary

### Multi-Tenant Isolation Pattern
```sql
-- Most tables use this for SELECT
USING (can_access_tenant(tenant_id))

-- Most tables use this for INSERT
WITH CHECK (tenant_id = current_tenant_id())
```

### Role-Based Restrictions Pattern
```sql
-- Brand Admin only operations
USING (is_brand_admin() AND tenant_id = current_tenant_id())

-- Super Admin operations
USING (is_super_admin())
```

### Self-Access Pattern
```sql
-- Users managing their own data
USING (id = auth.uid())
```

### Immutable Logs Pattern
```sql
-- Can create but not update
SELECT: can_access_tenant(tenant_id)
INSERT: true
UPDATE: (none)
DELETE: is_super_admin()
```

---

## ⚠️ Security Best Practices

1. **Always use helper functions** - Don't inline auth.uid() or direct queries
2. **Test policies thoroughly** - Verify each role can only access appropriate data
3. **Never bypass RLS in production** - Even for "trusted" code
4. **Use service role carefully** - Only for system operations, never expose to frontend
5. **Audit regularly** - Check pg_policies periodically for unexpected changes
6. **Validate constraints** - RLS is not a substitute for data validation
7. **Monitor performance** - Complex RLS policies can impact query performance

---

## 🎯 Common Use Cases

### Allow User to Update Their Profile
```sql
-- Policy already exists: "Users can update themselves"
-- User can update their name, but not role or tenant
```

### Brand Admin Invites New User
```sql
-- 1. Brand admin creates invite (allowed by policy)
-- 2. New user signs up
-- 3. Bootstrap function accepts invite
-- 4. New user joins tenant with specified role
```

### Super Admin Views All Data
```sql
-- All tables have "Super admins can view all" policy
-- Super admin sees data across all tenants
```

### System Updates Job Status
```sql
-- Backend uses service role key
-- Service role bypasses RLS
-- Updates job status via API endpoint
```

---

**End of RLS Policies Reference**

For implementation details, see: `/supabase/migrations/01_complete_schema.sql`
