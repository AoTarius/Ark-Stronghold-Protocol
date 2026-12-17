from fastapi import APIRouter, Depends, HTTPException

from app.api.admin.management import database, identity
from app.services.build_transfer import Mode, Strict, execute, export_file, plan

router = APIRouter(prefix="/api/admin/builds", dependencies=[Depends(identity)])


class Export(Strict):
    ids: list[int] | None = None


class Import(Strict):
    document: dict
    mode: Mode = "skip"
    token: str | None = None


@router.post("/export")
def download(body: Export, db=Depends(database)):
    try:
        return export_file(db, body.ids)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post("/import")
def upload(body: Import, db=Depends(database), uid=Depends(identity)):
    try:
        report, actions = plan(db, body.document, body.mode)
        if body.token is None:
            return report
        if body.token != report["token"]:
            raise HTTPException(409, "文件或数据库已变化，请重新预览")
        return execute(db, uid, report, actions)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
