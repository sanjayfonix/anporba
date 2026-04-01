# Anproba AI - Quick Reference Guide

## 🚀 Quick Access URLs

### User Dashboards
- **Main User Dashboard:** `/dashboard`
- **Shop:** `/shop`
- **Virtual Try-On:** `/try-on`

### Brand Dashboard
- **Overview:** `/brand/dashboard`
- **Garments:** `/brand/garments`
- **Try-On Jobs:** `/brand/jobs`
- **API Keys:** `/brand/api-keys`
- **Team Members:** `/brand/team`
- **Analytics:** `/brand/analytics`
- **🆕 Subscription Plans:** `/brand/subscription`
- **🆕 Payment & Billing:** `/brand/payment`
- **Settings:** `/brand/settings`

### Admin Panel
- **Tenants:** `/admin/tenants`
- **All Jobs:** `/admin/jobs`
- **System Health:** `/admin/health`
- **Billing:** `/admin/billing`

---

## 🔑 Test Credentials

### Admin Access
- **Email:** stanifex31@yahoo.com
- **Password:** (any password in demo mode)
- **Access:** All dashboards (User, Brand, Admin)

### Regular User
- **Email:** (any email)
- **Password:** (any password in demo mode)
- **Access:** User dashboard only

---

## 💳 Test Payment Cards

Use these card numbers for testing payment flow:

### Visa Success
```
Card Number: 4242 4242 4242 4242
Expiry: 12/27
CVC: 123
Name: Test User
```

### Mastercard Success
```
Card Number: 5555 5555 5555 4444
Expiry: 12/27
CVC: 123
Name: Test User
```

**Note:** All payments are simulated - no real charges occur.

---

## 📊 Mock Data Overview

### Brands (Admin Panel)
1. **Hugo Boss** - Enterprise, €12,450 revenue, 45,230 jobs
2. **Adidas Deutschland** - Pro, €5,890 revenue, 18,750 jobs
3. **Zalando** - Enterprise, €28,940 revenue, 87,650 jobs
4. **Tom Tailor** - Basic, €890 revenue, 3,420 jobs
5. **Peek & Cloppenburg** - Pro (Inactive), €3,670 revenue, 12,340 jobs

### Current Plan (Brand Dashboard)
- **Plan:** Pro
- **Price:** €299/month
- **Usage:** 12,450 / 20,000 try-ons (62%)

### Invoices (Payment Page)
- **Latest:** INV-2026-02-001 - €299 (Paid)
- **Total:** 4 invoices available for download

---

## 🎨 Pricing Plans Quick Reference

| Plan       | Price/Month | Try-Ons Range    | Best For           |
|------------|-------------|------------------|--------------------|
| Basic      | €99         | 500 - 5K         | Small brands       |
| Pro ⭐     | €299        | 5K - 20K         | Growing brands     |
| Enterprise | €799        | 20K - 100K       | Large retailers    |
| Custom     | Contact     | 100K+            | Corporations       |

---

## 🎯 Feature Locations

### Back to Dashboard Button
- **Location:** Bottom of sidebar (Brand + Admin dashboards)
- **Function:** Returns to `/dashboard` (main user dashboard)
- **Icon:** Arrow left

### Dark Mode Toggle
- **Location:** Top right corner (Brand + Admin dashboards)
- **Icons:** 🌙 Moon (light mode) / ☀️ Sun (dark mode)
- **Default:** Light mode

### Subscription Management
- **Access:** Brand Dashboard → Subscription
- **Features:** View plans, upgrade, contact sales
- **Path:** `/brand/subscription`

### Payment Management
- **Access:** Brand Dashboard → Payment (via Subscription)
- **Features:** Pay, manage methods, view invoices
- **Path:** `/brand/payment`

### Admin Access Card
- **Visible For:** stanifex31@yahoo.com only
- **Location:** Top of user dashboard
- **Buttons:** User / Brand / Admin dashboards

---

## 🔧 Common Tasks

### Change Subscription Plan
1. Go to `/brand/subscription`
2. Click upgrade button on desired plan
3. Complete payment at `/brand/payment`
4. Confirm and pay

### Download Invoice
1. Go to `/brand/payment`
2. Click "Invoices" tab
3. Click "Download" button for desired invoice
4. Toast notification confirms download

### Add Payment Method
1. Go to `/brand/payment`
2. Click "Payment Methods" tab
3. Fill out card form
4. Click "Add Payment Method"

### View System Health
1. Go to `/admin/health`
2. View real-time metrics
3. Auto-refreshes every 10 seconds

### Manage Tenants
1. Go to `/admin/tenants`
2. View all brand accounts
3. Change plans via dropdown
4. Enable/disable accounts

---

## 🐛 Troubleshooting

### "User Dashboard" button does nothing
- **Expected:** Button navigates to `/dashboard`
- **If already on `/dashboard`:** No visible change (correct behavior)
- **Purpose:** Shows current dashboard, allows return from other dashboards

### Dark mode not working
- **Check:** Look for toggle button in top right
- **Default:** Should start in light mode
- **Toggle:** Click moon/sun icon to switch

### Payment not processing
- **Remember:** All payments are simulated
- **Delay:** 2-second processing simulation
- **Success:** Shows toast and redirects to subscription page

### Admin panel not showing data
- **Check:** Using correct URL (`/admin/tenants`, etc.)
- **Data:** All mock data should load within 500ms
- **Refresh:** Click refresh buttons where available

### Subscription upgrade not working
1. Make sure you're on `/brand/subscription`
2. Click upgrade button (not "Current Plan")
3. Complete payment form at `/brand/payment`
4. Wait for 2-second processing
5. Check for success notification

---

## 📱 Mobile Testing

### Recommended Viewports
- **iPhone 12/13:** 390 x 844
- **Pixel 5:** 393 x 851
- **iPad:** 768 x 1024
- **iPad Pro:** 1024 x 1366

### Mobile Features
- ✅ Hamburger menu for navigation
- ✅ Sidebar slides in from left
- ✅ All forms are usable
- ✅ Tables scroll horizontally
- ✅ Cards stack vertically
- ✅ Buttons are touch-friendly

---

## 🎨 Color Reference

### Brand Colors
```css
--black: #000000
--white: #FFFFFF
--gray-dark: #666666
--gray-medium: #979797
--gray-light: #eeeeee
```

### Status Colors
```css
--success: #22c55e (green)
--error: #ef4444 (red)
--warning: #eab308 (yellow)
--info: #3b82f6 (blue)
```

---

## 📦 Component Usage

### Common Components

#### Card
```tsx
<Card className="border-[#979797]">
  <CardHeader>
    <CardTitle>Title</CardTitle>
  </CardHeader>
  <CardContent>Content</CardContent>
</Card>
```

#### Button
```tsx
<Button className="bg-black text-white">
  Click Me
</Button>
```

#### Badge
```tsx
<Badge className="bg-green-600">Active</Badge>
```

#### Form Input
```tsx
<Label htmlFor="name">Name</Label>
<Input id="name" placeholder="Enter name" />
```

---

## 🔄 State Management

### Mock Data State
- Managed in component state
- Resets on page refresh
- No persistence (demo only)

### Navigation State
- Dark mode: Session storage
- Current route: React Router
- Form data: Component state

---

## 📝 File Structure

```
/src/app/
├── layouts/
│   ├── BrandDashboardLayout.tsx (with back button)
│   ├── AdminPanelLayout.tsx (with back button)
│   └── RootLayout.tsx
├── pages/
│   ├── brand/
│   │   ├── SubscriptionPage.tsx (NEW)
│   │   ├── PaymentPage.tsx (NEW)
│   │   └── ... (existing pages)
│   ├── admin/
│   │   ├── TenantsPage.tsx (updated)
│   │   ├── AllJobsPage.tsx (updated)
│   │   ├── SystemHealthPage.tsx (updated)
│   │   └── BillingPage.tsx (updated)
│   └── DashboardPage.tsx
└── routes.tsx (updated)
```

---

## ⚡ Performance Tips

### Page Load
- Most pages load in < 500ms
- Mock data generation is instant
- No API calls (everything local)

### Optimization
- Images use lazy loading
- Components are code-split
- Minimal bundle size
- No heavy dependencies

---

## 🎓 Best Practices

### Testing
1. Always test in both light and dark mode
2. Check mobile responsiveness
3. Verify all navigation works
4. Test form validation
5. Confirm toast notifications appear

### Development
1. Use mock data for rapid prototyping
2. Follow existing component patterns
3. Maintain consistent styling
4. Keep TypeScript types updated
5. Add comments for complex logic

---

## 📞 Quick Help

### Need to...

**Add new pricing tier?**
→ Edit `/src/app/pages/brand/SubscriptionPage.tsx`

**Change mock brand data?**
→ Edit `/src/app/pages/admin/TenantsPage.tsx`

**Update invoice history?**
→ Edit `/src/app/pages/brand/PaymentPage.tsx`

**Modify subscription prices?**
→ Edit `pricingPlans` array in `SubscriptionPage.tsx`

**Change payment simulation delay?**
→ Modify `setTimeout` in `PaymentPage.tsx` (currently 2000ms)

---

## ✨ Tips & Tricks

1. **Fast Navigation:** Use browser back button to quickly navigate between dashboards
2. **Dark Mode:** Toggle persists within session (not across page refreshes)
3. **Form Testing:** Use autocomplete to quickly fill test data
4. **Invoice Download:** Simulated with toast notification (no actual file)
5. **Payment Testing:** Any 16-digit number works for card testing
6. **Admin Access:** Only stanifex31@yahoo.com sees admin access card
7. **Mock Data:** Randomized on page load for realistic variation

---

## 🏁 Quick Start Checklist

- [ ] Navigate to `/dashboard`
- [ ] Login as stanifex31@yahoo.com
- [ ] Click "Brand Dashboard" button
- [ ] Explore sidebar navigation
- [ ] Click "Subscription" link
- [ ] View all 4 pricing plans
- [ ] Click "Upgrade to Enterprise"
- [ ] Fill payment form
- [ ] Complete checkout
- [ ] Return to subscription page
- [ ] Click admin button in user dashboard
- [ ] Explore admin panel
- [ ] Try dark mode toggle
- [ ] Click back to dashboard button
- [ ] ✅ All features working!

---

**Last Updated:** March 6, 2026
**Version:** 1.0.0
**Status:** Production Ready (with mock data)
