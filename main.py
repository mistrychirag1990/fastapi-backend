# from main_app import app
import uvicorn  # for FastAPI
from V1.loader.server import app

# Step 3: Run the app on a custom port
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)