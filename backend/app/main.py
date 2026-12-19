from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api.admin.management import router as admin
from app.api.admin.transfer import router as transfer
from app.api.public.operators import router as operators
from app.api.public.planner import router as planner
from app.core.database import ROOT

app = FastAPI(title="Ark Stronghold Protocol")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
app.include_router(planner)
app.include_router(operators)
app.include_router(admin)
app.include_router(transfer)
app.mount("/assets", StaticFiles(directory=ROOT / "assets"))


@app.get("/builds/{build_id:int}", include_in_schema=False)
@app.get("/equipment", include_in_schema=False)
@app.get("/equipment/{item_id:int}", include_in_schema=False)
@app.get("/strategies", include_in_schema=False)
@app.get("/strategies/{item_id:int}", include_in_schema=False)
@app.get("/covenants", include_in_schema=False)
@app.get("/covenants/{item_id:int}", include_in_schema=False)
@app.get("/operators", include_in_schema=False)
@app.get("/operators/assist", include_in_schema=False)
@app.get("/operators/{operator_id:int}", include_in_schema=False)
@app.get("/operators/assist/{operator_id:int}", include_in_schema=False)
def player_page():
    return FileResponse(ROOT / "frontend/dist/index.html")


for name, path in (("admin", "/admin"), ("frontend", "/")):
    dist = ROOT / name / "dist"
    if dist.is_dir():
        app.mount(path, StaticFiles(directory=dist, html=True), name=name)
