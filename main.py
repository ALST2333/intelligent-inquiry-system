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

import socket

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

@app.on_event("startup")
async def startup_event():
    local_ip = get_local_ip()
    print("=" * 60)
    print("      智能询价系统 - 服务已启动")
    print("=" * 60)
    print(f"  本机访问: http://localhost:8081")
    print(f"  局域网访问: http://{local_ip}:8081")
    print(f"  API文档: http://{local_ip}:8081/docs")
    print("=" * 60)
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