# Anproba AI - Testing Checklist

## Overview
This document provides a comprehensive testing checklist for all new features and bug fixes implemented.

## âœ… Testing Instructions

### 1. Navigation & Back Buttons

#### Brand Dashboard
1. Navigate to `/brand/dashboard`
2. Check sidebar has "Back to Dashboard" button at the bottom
3. Click "Back to Dashboard" - should navigate to `/dashboard`
4. Verify logout button also works

#### Admin Panel
1. Navigate to `/admin/tenants`
2. Check sidebar has "Back to Dashboard" button at the bottom
3. Click "Back to Dashboard" - should navigate to `/dashboard`
4. Verify dark mode toggle button is present
5. Verify logout button also works

### 2. Dark Mode Toggle

#### Brand Dashboard
1. Navigate to `/brand/dashboard`
2. Verify page loads in **light mode** by default
3. Click dark mode toggle (moon icon in top right)
4. Verify entire dashboard switches to dark mode
5. Click again (sun icon) to return to light mode
6. Verify toggle works on all brand dashboard pages

#### Admin Panel
1. Navigate to `/admin/tenants`
2. Verify page loads in **light mode** by default
3. Click dark mode toggle (moon icon in top right)
4. Verify entire admin panel switches to dark mode
5. Click again (sun icon) to return to light mode
6. Verify toggle works on all admin panel pages

### 3. Admin Panel - Mock Data

#### Tenants Page (`/admin/tenants`)
1. Navigate to `/admin/tenants`
2. Verify 5 tenant cards display:
   - Hugo Boss (Enterprise, Active)
   - Adidas Deutschland (Pro, Active)
   - Zalando (Enterprise, Active)
   - Tom Tailor (Basic, Active)
   - Peek & Cloppenburg (Pro, Inactive)
3. Verify each card shows:
   - Total Jobs count
   - Total Revenue in Euros
   - Plan dropdown (Basic/Pro/Enterprise)
   - Enable/Disable button
4. Change a plan dropdown - verify toast notification
5. Click Enable/Disable button - verify status changes
6. Verify all statistics are properly formatted

#### All Jobs Page (`/admin/jobs`)
1. Navigate to `/admin/jobs`
2. Verify 25 jobs display in table
3. Verify table columns:
   - Job ID (truncated with "...")
   - Tenant name
   - Garment name
   - Status badge (colored: green/blue/yellow/red)
   - Latency (ms)
   - Created date (formatted)
   - Actions (Retry button for failed jobs)
4. Click Refresh button - verify jobs reload
5. Find a failed job and click Retry
6. Verify toast notification shows success
7. Verify job status changes to "pending"

#### System Health Page (`/admin/health`)
1. Navigate to `/admin/health`
2. Verify 6 metric cards display:
   - Active Jobs
   - Failed Jobs (24h)
   - Total Jobs (24h)
   - Active Tenants (should show 5)
   - Queue Length
   - GPU Status (should show "Healthy")
3. Wait 10 seconds - verify metrics auto-refresh
4. Verify "All systems operational" status shows
5. Verify last updated time displays

#### Billing Page (`/admin/billing`)
1. Navigate to `/admin/billing`
2. Verify Total Revenue card shows sum of all tenants
3. Verify Total Jobs card shows total count
4. Verify tenant breakdown table shows all 5 tenants
5. Verify revenue is displayed in Euros (â‚¬)
6. Verify Active/Inactive badges show correctly

### 4. Subscription System

#### Subscription Plans Page (`/brand/subscription`)
1. Navigate to `/brand/subscription`
2. Verify "Current Plan" status card shows:
   - Plan name (Pro Plan)
   - Monthly price (â‚¬299)
   - Next billing date
   - Active badge
3. Verify 4 pricing cards display:

   **Basic Plan (â‚¬99/month)**
   - 500 - 5,000 try-ons/month label
   - 7 features listed
   - "Upgrade to Basic" button

   **Pro Plan (â‚¬299/month)** â­
   - "Most Popular" badge
   - 5,000 - 20,000 try-ons/month label
   - 9 features listed
   - "Current Plan" button (disabled)
   - Card has black border and is slightly larger

   **Enterprise Plan (â‚¬799/month)**
   - 20,000 - 100,000 try-ons/month label
   - 11 features listed
   - "Upgrade to Enterprise" button

   **Custom Plan (Contact Us)**
   - 100,000+ - Unlimited label
   - 8 features listed
   - "Contact Sales" button

4. Click "Contact Sales" button
5. Verify contact dialog opens
6. Fill out form:
   - Company Name: "Test Brand "
   - Contact Name: "John Doe"
   - Email: "john@testbrand.com"
   - Phone: "+49 123 456 789"
   - Expected Volume: "200,000 try-ons per month"
   - Message: "We need custom integration"
7. Click "Submit Inquiry"
8. Verify success toast notification
9. Verify dialog closes

10. Click "Upgrade to Enterprise" button
11. Verify navigation to payment page with planId in state

### 5. Payment System

#### Payment Page - Checkout Flow (`/brand/payment?planId=enterprise`)
1. Navigate from subscription page by clicking upgrade
2. Verify checkout layout with two columns:

   **Left: Payment Details**
   - Cardholder Name field
   - Card Number field (with card icon)
   - Expiry Date field (MM/YY)
   - CVC field (password type)
   - Security message with lock icon

   **Right: Order Summary**
   - Plan name (Enterprise Plan)
   - Monthly subscription: â‚¬799
   - Tax (19% VAT): â‚¬151.81
   - Total due today: â‚¬950.81
   - "Confirm & Pay" button

3. Fill out payment form:
   - Name: "John Doe"
   - Card: "4242 4242 4242 4242" (verify auto-spacing)
   - Expiry: "1227" (verify formats to "12/27")
   - CVC: "123"

4. Click "Confirm & Pay"
5. Verify button shows loading state with spinner
6. Wait 2 seconds for processing
7. Verify success toast notification
8. Verify redirect to `/brand/subscription`

#### Payment Page - Regular Access (`/brand/payment`)
1. Navigate directly to `/brand/payment`
2. Verify tab navigation shows:
   - Overview
   - Payment Methods
   - Invoices

   **Overview Tab**
   - Current Subscription card shows:
     - Pro Plan
     - â‚¬299/month + VAT
     - Next billing date
     - Payment method (â€¢â€¢â€¢â€¢ 4242)
     - "Change Plan" button
   - Usage This Month card shows:
     - Virtual Try-Ons progress bar (12,450/20,000 = 62.25%)
     - API calls count
     - Storage used

   **Payment Methods Tab**
   - Saved payment methods list shows:
     - Visa â€¢â€¢â€¢â€¢ 4242
     - Expires 12/2027
     - "Default" badge
     - "Remove" button
   - Add Payment Method form:
     - All fields present
     - Submit adds new card
     - Success toast shows

   **Invoices Tab**
   - Table shows 4 invoices:
     - INV-2026-02-001 | Feb 1, 2026 | Pro | â‚¬299 | Paid
     - INV-2026-01-001 | Jan 1, 2026 | Pro | â‚¬299 | Paid
     - INV-2025-12-001 | Dec 1, 2025 | Pro | â‚¬299 | Paid
     - INV-2025-11-001 | Nov 1, 2025 | Basic | â‚¬99 | Paid
   - Download buttons work (show toast)
   - Dates formatted in German locale

3. Test adding a payment method:
   - Fill form with valid data
   - Submit form
   - Verify new card appears in list
   - Verify success toast

### 6. Brand Dashboard - Subscription Link

1. Navigate to `/brand/dashboard`
2. Verify sidebar shows navigation items in order:
   - Overview
   - Garments
   - Try-On Jobs
   - API Keys
   - Team Members
   - Analytics
   - **Subscription** (new)
   - Settings
3. Click "Subscription" link
4. Verify navigation to subscription page

### 7. User Dashboard - Admin Access

1. Login as admin user (stanifex31@yahoo.com)
2. Navigate to `/dashboard`
3. Verify "Admin Access" card shows with 3 buttons:
   - User Dashboard (Personal Account)
   - Brand Dashboard (Partner Portal)
   - Admin Panel (System Management)
4. Click "User Dashboard" - verify stays on `/dashboard`
5. Click "Brand Dashboard" - verify navigates to `/brand/dashboard`
6. Click "Admin Panel" - verify navigates to `/admin/tenants`

### 8. Mobile Responsiveness

#### Test on Mobile (< 768px)
1. Open mobile view in browser DevTools
2. Test Brand Dashboard:
   - Hamburger menu shows
   - Sidebar opens/closes correctly
   - Back button works
   - Dark mode toggle accessible
3. Test Admin Panel:
   - Hamburger menu shows
   - Sidebar opens/closes correctly
   - Back button works
   - Dark mode toggle accessible
4. Test Subscription page:
   - Cards stack vertically
   - All content readable
5. Test Payment page:
   - Checkout layout stacks vertically
   - Forms are usable
   - Tables scroll horizontally

## ðŸ› Known Issues / Expected Behavior

### User Dashboard Button
- The "User Dashboard" button in Admin Access card navigates to `/dashboard`
- This is the **current page**, so it appears to do nothing
- This is **expected behavior** - the button represents the current dashboard view
- Users are already on their personal dashboard

### Mock Data
- All data is simulated for demo purposes
- No real database connections
- Data resets on page refresh
- Payment processing is simulated (2-second delay)

### Warnings
- No console warnings should appear
- All React keys are properly set
- No missing dependencies in useEffect hooks

## ðŸ“Š Performance Checks

1. **Page Load Times**
   - All pages should load in < 1 second
   - No layout shifts during load
   - Images load progressively

2. **Interactions**
   - Button clicks respond immediately
   - Form inputs have no lag
   - Navigation is instant

3. **Animations**
   - Dark mode toggle is smooth
   - Card hover effects work
   - Loading spinners animate correctly

## âœ¨ Final Verification

### Before Submitting
- [ ] All navigation works
- [ ] All back buttons function
- [ ] Dark mode is optional (not default)
- [ ] Mock data displays correctly
- [ ] Subscription plans show correctly
- [ ] Payment flow completes
- [ ] Invoices display and download
- [ ] No console errors
- [ ] No React warnings
- [ ] Responsive on mobile
- [ ] All forms validate
- [ ] All toasts appear
- [ ] All badges show correct colors
- [ ] All amounts in Euros (â‚¬)
- [ ] All dates formatted correctly

## ðŸŽ¯ Success Criteria

The implementation is successful if:
1. âœ… Users can navigate between all dashboards easily
2. âœ… Dark mode is optional, not forced
3. âœ… Admin panel has realistic demo data
4. âœ… Subscription tiers are clear and actionable
5. âœ… Payment flow is intuitive and complete
6. âœ… Invoice system works correctly
7. âœ… No errors or warnings in console
8. âœ… All features work on mobile
9. âœ… Performance is acceptable
10. âœ… Code is production-ready

---

**Testing Complete!** âœ…

If all items pass, the implementation is ready for demo and client review.

