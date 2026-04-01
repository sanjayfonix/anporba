# Anproba AI – Virtual Try-On & Size Recommendation

## Architecture Overview

```
┌──────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Frontend   │────▶│  FastAPI Backend  │────▶│  Google Colab   │
│  (React/Vite)│     │  (localhost:8000) │     │  (GPU / ngrok)  │
└──────────────┘     └──────────────────┘     └─────────────────┘
                            │
                            ▼
                     ┌──────────────┐
                     │  n8n Workflow │
                     │  (optional)  │
                     └──────────────┘
```

The system works in **two modes**:

| Mode | Description | Requirements |
|------|-------------|-------------|
| **Local** | MediaPipe pose detection + PIL compositing on your machine | Python 3.10+, CPU |
| **Colab** | Full AI pipeline on Google Colab GPU via ngrok tunnel | Google account, ngrok token |

---

## Quick Start (5 minutes)

### Step 1 – Start the FastAPI Backend

```bash
cd backend
pip install -r requirements.txt
python main.py
```

The backend starts at `http://localhost:8000`. Verify:
```bash
curl http://localhost:8000/api/health
```

### Step 2 – Configure the Frontend

The frontend automatically detects the backend at `http://localhost:8000`.

To use a different URL, set in a `.env` file at the project root:
```
VITE_TRYON_API_URL=http://localhost:8000
```

### Step 3 – Start the Frontend

```bash
npm install
npm run dev
```

### Step 4 – Test It

1. Navigate to the **Virtual Try-On** page
2. Upload a full-body person photo
3. The AI will analyze body measurements and recommend a size
4. Select a clothing product
5. The try-on image is generated and displayed

---

## Google Colab Setup (Optional – for GPU inference)

For better results, run the AI models on Google Colab's free GPU:

### Step 1 – Open the Notebook

Upload `backend/colab/Anproba_AI_Virtual_TryOn_Colab.ipynb` to Google Colab.

### Step 2 – Enable GPU Runtime

`Runtime → Change runtime type → T4 GPU`

### Step 3 – Set Your ngrok Token

Get a free token at https://dashboard.ngrok.com/get-started/your-authtoken

Paste it into **Cell 2** of the notebook.

### Step 4 – Run All Cells

The last cell prints a public URL like:
```
🚀 COLAB API IS LIVE!
📡 Public URL: https://xxxx-xx-xxx.ngrok-free.app
```

### Step 5 – Connect Backend to Colab

Create `backend/.env`:
```
COLAB_ENDPOINT=https://xxxx-xx-xxx.ngrok-free.app
```

Restart the backend. It will now forward heavy inference to Colab.

---

## n8n Workflow Setup (Optional)

Import `backend/n8n/workflow.json` into your n8n instance:

1. Open n8n (self-hosted or cloud)
2. Go to **Workflows → Import**
3. Upload `workflow.json`
4. Set the environment variable `FASTAPI_URL` to your backend URL
5. Activate the workflow

The n8n workflow provides a webhook at `/webhook/comify-tryon` that:
- Routes requests (try-on vs size recommendation)
- Validates input
- Calls the FastAPI backend
- Formats and returns results

To connect the backend to n8n, set in `backend/.env`:
```
N8N_WEBHOOK_URL=https://your-n8n-instance/webhook/comify-tryon
```

---

## API Reference

### POST `/api/size-recommendation`

Analyze a person photo and return body measurements + size recommendation.

**Request:** `multipart/form-data`
| Field | Type | Description |
|-------|------|-------------|
| `person_image` | File | Full-body person photo (JPEG/PNG, max 5MB) |

**Response:**
```json
{
  "bodyDetected": true,
  "confidence": 0.97,
  "bodyMeasurements": {
    "shoulders": 42.3,
    "chest": 102.5,
    "waist": 85.2,
    "hips": 98.7,
    "height": 175.0
  },
  "poseDetection": {
    "detected": true,
    "pose": "standing",
    "landmarks": [...]
  },
  "recommendedSize": "L",
  "clothingFitPrediction": {
    "tops": "L",
    "bottoms": "L",
    "dresses": "L"
  }
}
```

### POST `/api/generate-tryon`

Generate a virtual try-on image.

**Request:** `multipart/form-data`
| Field | Type | Description |
|-------|------|-------------|
| `person_image` | File | Full-body person photo |
| `garment_image` | File | Clothing product image |
| `category` | String | `tops`, `bottoms`, or `dresses` |

**Response:**
```json
{
  "try_on_image_url": "/outputs/tryon_abc123.jpg",
  "recommended_size": "M",
  "bodyMeasurements": {...},
  "confidence": 0.96
}
```

### POST `/api/generate-tryon-b64`

Same as above but accepts/returns base64 (for n8n / programmatic use).

### GET `/api/health`

```json
{
  "status": "ok",
  "mode": "local",
  "colab_endpoint": null
}
```

---

## Project Structure

```
backend/
├── main.py                  # FastAPI server (all endpoints)
├── requirements.txt         # Python dependencies
├── .env.example             # Environment variable template
├── outputs/                 # Generated images (auto-created)
├── colab/
│   └── Anproba_AI_Virtual_TryOn_Colab.ipynb  # Google Colab notebook
└── n8n/
    └── workflow.json        # n8n workflow export

src/app/utils/
└── tryonApi.ts              # Frontend API client

src/app/pages/
└── VirtualTryOnPageEnhanced.tsx  # Updated (connected to backend)

src/app/components/
├── TryOnWidget.tsx               # Updated (connected to backend)
└── ProfessionalVirtualTryOn.tsx  # Unchanged (client-side fallback)
```

---

## How It Works

### Size Recommendation Pipeline

1. User uploads a full-body photo
2. Frontend sends it to `POST /api/size-recommendation`
3. Backend runs **MediaPipe Pose** to detect 33 body landmarks
4. Pixel distances between landmarks (shoulders, hips, etc.) are measured
5. A scale factor is computed using assumed average height (~170cm)
6. Measurements are mapped to the nearest size using a size chart
7. Results returned to frontend and displayed

### Virtual Try-On Pipeline

1. User selects a clothing product
2. Frontend sends person photo + garment image to `POST /api/generate-tryon`
3. Backend detects body pose landmarks
4. Garment image background is removed
5. Garment is warped/scaled to match body proportions
6. Composited onto the person photo with blending
7. Result image saved and URL returned
8. Frontend displays the generated image

### Fallback Behavior

If the backend is unreachable:
- Size recommendation falls back to **random simulation** (demo mode)
- Try-on uses the existing **ProfessionalVirtualTryOn** client-side canvas composite
- A "(demo mode)" label is shown in toast notifications

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "Could not detect a person" | Upload a clearer full-body photo with good lighting |
| Backend not connecting | Check that `python main.py` is running on port 8000 |
| CORS errors | The backend allows all origins by default |
| Colab disconnects | Re-run the Colab notebook cells; ngrok URL changes each time |
| Low-quality try-on | Use Colab mode for GPU-powered processing |
