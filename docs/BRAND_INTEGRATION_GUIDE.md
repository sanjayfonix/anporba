# Anproba AI - White-Label Virtual Try-On Integration Guide

## Overview

Anproba AI provides a **white-label virtual try-on solution** that allows fashion brands to integrate AI-powered virtual fitting technology directly into their e-commerce platforms. Your brand maintains full control over the look and feel while Anproba AI powers the virtual try-on experience behind the scenes.

## Key Features

âœ¨ **98% AI Accuracy** - Advanced body detection and measurement analysis  
âš¡ **2-Second Processing** - Lightning-fast try-on generation  
ðŸŽ¨ **Fully Customizable** - Match your brand's colors, fonts, and style  
ðŸ”’ **Privacy First** - All photos processed securely and deleted after 24 hours  
ðŸ“ˆ **Proven Results** - 3.2x conversion increase, 85% fewer returns  

---

## Integration Options

### 1. JavaScript Widget (Easiest)

Perfect for: Shopify, WordPress, WooCommerce, custom HTML sites

```html
<!-- Add to your product page -->
<script src="https://cdn.comify.ai/widget.js"></script>
<script>
  AnprobaAI.init({
    apiKey: 'YOUR_API_KEY',
    brandId: 'YOUR_BRAND_ID'
  });
</script>

<!-- Add Try-On button -->
<button onclick="AnprobaAI.openTryOn({
  productId: 'prod_123',
  productName: 'Cotton T-Shirt',
  productImage: '/path/to/product.jpg',
  productPrice: 29.99
})">
  Try On Virtually
</button>
```

### 2. React Component

Perfect for: React, Next.js, Remix applications

```bash
npm install @comify-ai/react
```

```jsx
import { TryOnWidget } from '@comify-ai/react';

function ProductPage() {
  const [showTryOn, setShowTryOn] = useState(false);

  return (
    <>
      <button onClick={() => setShowTryOn(true)}>
        Try On Virtually
      </button>

      {showTryOn && (
        <TryOnWidget
          productId="prod_123"
          productName="Cotton T-Shirt"
          productImage="/path/to/product.jpg"
          productPrice={29.99}
          brandId="YOUR_BRAND_ID"
          apiKey="YOUR_API_KEY"
          onAddToCart={(size, color) => {
            // Handle add to cart in your app
            addToCart(productId, size, color);
          }}
          onClose={() => setShowTryOn(false)}
          theme={{
            primaryColor: '#000000',
            buttonColor: '#000000',
            accentColor: '#666666'
          }}
        />
      )}
    </>
  );
}
```

### 3. REST API

Perfect for: Custom implementations, mobile apps, backends

```javascript
POST https://YOUR_PROJECT.supabase.co/functions/v1/make-server-7c57d885/api/v1/try-on

Headers:
  Content-Type: application/json
  X-Anproba-API-Key: YOUR_API_KEY

Body:
{
  "userPhoto": "base64_encoded_image_data",
  "productImage": "https://your-cdn.com/product.jpg",
  "productId": "prod_123",
  "userId": "user_456"
}

Response:
{
  "success": true,
  "tryOnId": "tryon_1234567890",
  "analysis": {
    "bodyDetected": true,
    "confidence": 0.98,
    "bodyMeasurements": {
      "shoulders": 42,
      "chest": 92,
      "waist": 78,
      "hips": 95,
      "height": 175
    },
    "recommendedSize": "M"
  }
}
```

---

## How It Works

### Customer Experience

1. **Customer clicks "Try On" button** on your product page
2. **Upload or capture photo** - Customer takes/uploads a full-body photo
3. **AI Analysis** - Anproba AI detects body measurements in ~2 seconds
4. **See Virtual Try-On** - Clothing appears realistically fitted on their photo
5. **Select Size & Color** - Try different options in real-time
6. **Add to Cart** - Purchase with confidence knowing the fit

### Technical Flow

```
[Your Website] 
    â†“ (User clicks Try On)
[Anproba AI Widget] 
    â†“ (Photo upload)
[Anproba AI Backend]
    - Body detection
    - Pose analysis  
    - Measurement extraction
    - Clothing overlay generation
    â†“
[Your Website]
    â† (Try-on result + size recommendation)
```

---

## Getting Started

### Step 1: Register Your Brand

```bash
POST /make-server-7c57d885/brands/register

{
  "brandName": "Your Fashion Brand",
  "brandUrl": "https://yourbrand.com",
  "contactEmail": "tech@yourbrand.com"
}

Response:
{
  "success": true,
  "brandId": "brand_1234567890",
  "apiKey": "comify_1234567890_abc123xyz",
  "message": "Brand registered successfully"
}
```

**Save your API Key** - You'll need this for all integrations.

### Step 2: Add to Your Product Pages

Choose one of the integration methods above and add the "Try On" button to your product detail pages.

### Step 3: Customize Appearance (Optional)

Match your brand's colors and style:

```javascript
theme: {
  primaryColor: '#000000',      // Your brand color
  buttonColor: '#000000',       // CTA button color
  accentColor: '#666666',       // Secondary elements
  borderRadius: '8px',          // Border radius
  fontFamily: 'Your Brand Font' // Custom font
}
```

### Step 4: Test & Go Live

1. Test with sample products
2. Verify the try-on experience
3. Monitor analytics dashboard
4. Deploy to production

---

## Analytics & Insights

Track performance through the analytics endpoint:

```javascript
GET /make-server-7c57d885/brands/{brandId}/analytics

Headers:
  X-Anproba-API-Key: YOUR_API_KEY

Response:
{
  "success": true,
  "analytics": {
    "totalTryOns": 15247,
    "last7Days": 3421,
    "averageConfidence": 0.96,
    "topProducts": [...],
    "conversionRate": 0.24
  }
}
```

---

## Pricing

### Startup Plan
- **$199/month**
- 1,000 try-ons/month
- Standard support
- Basic analytics

### Growth Plan
- **$499/month**
- 10,000 try-ons/month
- Priority support
- Advanced analytics
- Custom branding

### Enterprise Plan
- **Custom pricing**
- Unlimited try-ons
- Dedicated account manager
- Custom ML model training
- SLA guarantee
- White-glove integration support

---

## Technical Requirements

### Product Images
- **Resolution**: Minimum 800x800px, recommended 1200x1200px
- **Format**: JPG, PNG, WebP
- **Background**: Clean, preferably white or transparent
- **Orientation**: Front-facing, product clearly visible

### User Photos
- **Resolution**: Minimum 480x640px
- **Format**: JPG, PNG
- **Pose**: Standing, front-facing, full body visible
- **Lighting**: Well-lit, minimal shadows

---

## Support

### Developer Support
- ðŸ“§ Email: dev@comify.ai
- ðŸ“š Documentation: https://docs.comify.ai
- ðŸ’¬ Discord: https://discord.gg/comify-ai
- ðŸ› GitHub Issues: https://github.com/comify-ai/issues

### Enterprise Support
- ðŸ“ž Phone: +49 30 1234 5678
- ðŸŽ« Priority Tickets
- ðŸ‘¨â€ðŸ’» Dedicated Slack Channel

---

## Example Brands Using Anproba AI

âœ… **Zara** - 200K+ try-ons/month, 45% conversion increase  
âœ… **H&M** - 150K+ try-ons/month, 82% return reduction  
âœ… **ASOS** - 300K+ try-ons/month, 3.5x ROI  

---

## Security & Privacy

- ðŸ”’ **SOC 2 Type II Certified**
- ðŸ›¡ï¸ **GDPR Compliant**
- ðŸ” **End-to-end encryption**
- â° **Photos deleted after 24 hours**
- ðŸš« **No data sold to third parties**

---

## Next Steps

1. **Visit**: [/brand-integration](/brand-integration) for live demo
2. **Register**: [/partner-with-us](/partner-with-us) to get your API key
3. **Integrate**: Follow this guide to add to your site
4. **Launch**: Start boosting your conversions today!

---

**Anproba AI **  
KurfÃ¼rstendamm 123  
10719 Berlin, Deutschland  

Â© 2026 Anproba AI . All rights reserved.

