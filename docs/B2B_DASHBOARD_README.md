# Anproba AI - B2B SaaS Dashboard Documentation

## Overview

The Anproba AI B2B SaaS Dashboard is a production-ready, multi-tenant platform that enables fashion brands to integrate AI-powered virtual try-on technology into their business operations. This system provides two main interfaces:

1. **Brand Dashboard** (`/brand/*`) - For fashion brands to manage their virtual try-on operations
2. **Admin Panel** (`/admin/*`) - For Anproba AI internal team to monitor and manage all tenants

## Architecture

### Multi-Tenant Structure

```
Anproba AI Platform
├── Super Admin (Anproba Internal)
│   └── Manages all tenants and system health
├── Tenant 1 (Fashion Brand A)
│   ├── Brand Admin
│   └── Brand Users
├── Tenant 2 (Fashion Brand B)
│   ├── Brand Admin
│   └── Brand Users
└── ... more tenants
```

### Technology Stack

**Frontend:**
- React 18 with TypeScript
- React Router v7 for routing
- Tailwind CSS v4 for styling
- Recharts for analytics visualization
- Shadcn/ui component library

**Backend:**
- Supabase (PostgreSQL + Auth + Storage)
- Deno Edge Functions (Hono framework)
- Row-Level Security (RLS) for data isolation

**Security:**
- JWT-based authentication
- Role-based access control (RBAC)
- Multi-tenant data isolation via RLS
- Secure API key management with hashing

## User Roles

### 1. Super Admin
**Access**: Full platform access
**Capabilities**:
- View all tenants and their data
- Monitor system health
- Manage tenant status (enable/disable)
- Update tenant plans
- View global billing and usage
- Retry failed jobs across all tenants

**Routes**:
- `/admin/tenants` - Manage all fashion brands
- `/admin/jobs` - Monitor all try-on jobs
- `/admin/health` - System health dashboard
- `/admin/billing` - Revenue and usage overview

### 2. Brand Admin
**Access**: Full access to their tenant's data
**Capabilities**:
- Manage team members (invite/remove)
- Upload and manage garments
- Generate and revoke API keys
- View analytics and usage
- Configure brand settings
- All Brand User capabilities

### 3. Brand User
**Access**: Read-only access to their tenant's data
**Capabilities**:
- View dashboard statistics
- View garments catalog
- Monitor try-on jobs
- View analytics
- Cannot invite users or manage API keys

## Brand Dashboard Features

### 1. Dashboard Overview (`/brand/dashboard`)
**Purpose**: Quick snapshot of platform performance

**Displays**:
- Try-ons this month
- Success rate percentage
- Average latency
- Active garments count
- Recent activity table

**Auto-refresh**: No (manual refresh needed)

### 2. Garment Management (`/brand/garments`)
**Purpose**: Upload and manage product catalog

**Features**:
- Upload garment images to Supabase Storage
- Categorize products (Top, Dress, Outerwear, Pants, Skirt, Accessories)
- Search and filter garments
- Archive/unarchive products
- Preview uploaded images

**Image Requirements**:
- Max size: 10MB
- Supported formats: JPG, PNG, WebP
- Recommended: Clean product photos without backgrounds

### 3. Try-On Jobs (`/brand/jobs`)
**Purpose**: Monitor virtual try-on processing

**Features**:
- Real-time job status tracking
- Auto-refresh every 5 seconds for active jobs
- View completed results
- See failure reasons
- Track processing latency

**Job Statuses**:
- `pending` - Queued for processing
- `processing` - Currently being processed
- `completed` - Successfully completed
- `failed` - Processing failed (with reason)

### 4. API Keys (`/brand/api-keys`)
**Purpose**: Manage programmatic access

**Features**:
- Generate new API keys
- View key metadata (last used, creation date)
- Revoke keys
- Copy keys to clipboard

**Important**:
- API keys are shown in full **only once** during generation
- Keys are stored as SHA-256 hashes in the database
- Revoked keys cannot be reactivated

**API Key Format**: `comify_[64-character-hex-string]`

### 5. Team Management (`/brand/team`)
**Purpose**: Manage team members (Brand Admin only)

**Features**:
- Invite new team members via email
- Assign roles (Brand Admin or Brand User)
- Remove team members
- View team member activity

**Invitation Flow**:
1. Admin invites user with email and role
2. Invite stored in `team_invites` table
3. User receives email (to be implemented)
4. User accepts and creates account
5. User added to tenant with assigned role

### 6. Analytics (`/brand/analytics`)
**Purpose**: Track usage and performance metrics

**Charts**:
- Try-ons per day (30-day bar chart)
- Success vs failure ratio (pie chart)
- Average latency trend (line chart)
- Estimated cost tracking

**Data Range**: Last 30 days

### 7. Settings (`/brand/settings`)
**Purpose**: Configure brand account

**Options**:
- Company information
- Contact details
- Website URL
- Plan information
- (Billing integration to be added)

## Admin Panel Features

### 1. Tenants Management (`/admin/tenants`)
**Displays**:
- All registered fashion brands
- Plan types and status
- Usage statistics per tenant
- Total jobs and costs

**Actions**:
- Enable/disable tenant accounts
- Change plan types (Starter, Professional, Enterprise)
- View tenant details

### 2. Global Jobs Monitor (`/admin/jobs`)
**Features**:
- View all try-on jobs across all tenants
- Filter by tenant
- Retry failed jobs
- View error logs and reasons

**Use Cases**:
- Debug failed jobs
- Monitor platform performance
- Identify problematic tenants

### 3. System Health (`/admin/health`)
**Metrics**:
- Active jobs count
- Failed jobs in last 24h
- Total jobs processed (24h)
- Active tenants count
- Queue length (mocked)
- GPU status (mocked)

**Auto-refresh**: Every 10 seconds

### 4. Billing Overview (`/admin/billing`)
**Displays**:
- Total platform revenue
- Total jobs processed
- Per-tenant breakdown:
  - Job count
  - Total costs
  - Plan type
  - Status

## API Integration

### Server-Side API Routes

All API routes are prefixed with `/make-server-7c57d885/`

**Dashboard Routes** (`/dashboard/*`):
- `GET /stats` - Dashboard statistics
- `GET /garments` - List garments
- `POST /garments` - Create garment
- `PUT /garments/:id` - Update garment
- `GET /jobs` - List jobs
- `POST /jobs` - Create job
- `GET /api-keys` - List API keys
- `POST /api-keys` - Generate API key
- `DELETE /api-keys/:id` - Revoke API key
- `GET /team` - List team members
- `POST /team/invite` - Invite member
- `DELETE /team/:id` - Remove member
- `GET /analytics` - Usage analytics
- `POST /upload-url` - Get signed upload URL

**Admin Routes** (`/admin/*`):
- `GET /tenants` - List all tenants
- `PUT /tenants/:id` - Update tenant
- `GET /jobs` - List all jobs
- `POST /jobs/:id/retry` - Retry failed job
- `GET /health` - System health
- `GET /billing` - Billing overview

### Authentication

All API requests must include JWT token:

```javascript
const token = localStorage.getItem('comify_token');

fetch(apiUrl, {
  headers: {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json',
  },
});
```

### File Uploads

Garment images use signed upload URLs:

1. Request signed URL: `POST /dashboard/upload-url`
2. Upload file to signed URL
3. Use returned file path in garment creation

## Data Flow

### Creating a Try-On Job

```
1. Brand uploads garment image → Supabase Storage
2. Garment metadata saved → garments table
3. User photo uploaded → Supabase Storage
4. Job created → try_on_jobs table (status: pending)
5. Backend processes job → External VTO engine
6. Job updated → status: completed/failed
7. Usage logged → usage_logs table
8. Frontend displays result
```

### Multi-Tenant Isolation

```sql
-- Every query automatically filtered by RLS
SELECT * FROM garments;

-- Internally becomes:
SELECT * FROM garments 
WHERE tenant_id = current_user_tenant_id()
OR current_user_role() = 'super_admin';
```

## Security Best Practices

### ✅ Do:
- Store JWT tokens in localStorage
- Always use Bearer authentication
- Hash API keys before storage
- Enforce RLS on all tables
- Validate user roles server-side
- Use signed URLs for file access

### ❌ Don't:
- Expose `SUPABASE_SERVICE_ROLE_KEY` in frontend
- Store raw API keys in database
- Trust client-side role checks
- Bypass RLS policies
- Share API keys between tenants

## UI Design System

### Color Palette

The dashboard uses a minimalistic black and white theme:

```css
--black: #000000
--dark-gray: #666666
--medium-gray: #979797
--light-gray: #eeeeee
--white: #ffffff
```

### Dark Mode (Admin Panel)

```css
--background: #000000
--card-bg: #1a1a1a
--card-border: #333333
--text-primary: #ffffff
--text-secondary: #979797
--accent: #a855f7 (purple-600)
```

### Components

Built with Radix UI primitives:
- Cards, Buttons, Inputs
- Selects, Dialogs, Badges
- Tables, Charts (Recharts)

## Development

### Running Locally

```bash
# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build
```

### Environment Variables

Required in Supabase Edge Functions:

```
SUPABASE_URL=your_project_url
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key
SUPABASE_ANON_KEY=your_anon_key
```

### Testing Access

**Brand Dashboard**: 
1. Create account via `/signup`
2. Ensure user exists in `users` table with `tenant_id`
3. Navigate to `/brand/dashboard`

**Admin Panel**:
1. Create super admin in `users` table with `role='super_admin'`
2. Navigate to `/admin/tenants`

## Deployment Checklist

- [ ] Database tables created in Supabase
- [ ] RLS policies configured
- [ ] Storage buckets created
- [ ] Edge Functions deployed
- [ ] Environment variables set
- [ ] Test tenant created
- [ ] Super admin account created
- [ ] API endpoints tested
- [ ] File upload working
- [ ] Authentication flow verified

## Future Enhancements

### Planned Features:
- Email notifications for team invites
- Webhook support for job status updates
- Advanced analytics and reporting
- Stripe billing integration
- White-label customization options
- Mobile app support
- Batch job processing
- A/B testing framework

### Scalability Considerations:
- Redis for job queue management
- CDN for image delivery
- Database connection pooling
- Horizontal scaling for Edge Functions
- Rate limiting per tenant
- Usage quotas by plan type

## Troubleshooting

### "Unauthorized" Error
**Cause**: Missing or invalid JWT token
**Fix**: Ensure user is logged in and token exists in localStorage

### Cannot See Data
**Cause**: RLS policy blocking access
**Fix**: Verify user's tenant_id matches data and RLS policies are correct

### Image Upload Fails
**Cause**: Missing storage bucket or permissions
**Fix**: Check bucket exists and user has upload permissions

### Jobs Stuck in "Pending"
**Cause**: Background processing not running
**Fix**: This is currently simulated; real implementation needs queue worker

## Support & Contact

**Documentation**: See `DATABASE_SETUP.md` for database configuration
**Technical Issues**: Contact Anproba AI technical support
**Feature Requests**: Submit via GitHub Issues or internal ticketing

## License

Proprietary - Anproba AI Platform
© 2026 Anproba AI. All rights reserved.
