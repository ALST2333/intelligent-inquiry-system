import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from database import engine, Base
from routes import router
import os

Base.metadata.create_all(bind=engine)

app = FastAPI(title="询价系统", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")

static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/", response_class=HTMLResponse)
async def root():
    html_path = os.path.join(static_dir, "index.html")
    if os.path.exists(html_path):
        with open(html_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read(), status_code=200)
    return HTMLResponse(content="""
        <html><body><h1>智能询价系统</h1><p>服务运行中，请访问 <a href="/docs">API文档</a></p></body></html>
    """, status_code=200)

@app.on_event("startup")
async def startup_event():
    print("Starting up...")
    asyncio.create_task(init_vector_service_later())

async def init_vector_service_later():
    await asyncio.sleep(1)
    try:
        import vector_service
        vector_service.init_vector_service()
    except Exception as e:
        print(f"Failed to init vector service: {e}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8081, reload=False)