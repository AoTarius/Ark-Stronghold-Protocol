"""Local admin sessions, live builds and staged catalog edits."""
import hashlib
import json
import secrets
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, ValidationError

from app.core.database import ROOT, connect
from app.services.system_info import system_info

router = APIRouter(prefix="/api/admin")
sessions = {}
CATALOG = ("covenants", "operators", "strategies", "equipment")
ARRAYS = {"recommended_covenants": "covenants", "required_covenants": "covenants", "required_operators": "operators",
          "recommended_strategies": "strategies", "recommended_equipment": "equipment", "covenant_ids": "covenants"}
NOW = "strftime('%Y-%m-%dT%H:%M:%fZ','now')"


def database(request: Request):
    if request.method != "GET" and request.headers.get("x-ark") != "admin":
        raise HTTPException(403, "请求来源无效")
    with closing(connect()) as db, db:
        db.execute("BEGIN" if request.method == "GET" else "BEGIN IMMEDIATE")
        try:
            yield db
        except sqlite3.IntegrityError as exc:
            raise HTTPException(409, "名称或版本号重复，或字段不符合要求") from exc


def identity(request: Request, db=Depends(database)):
    uid, expiry = sessions.get(request.cookies.get("ark"), (None, 0))
    if expiry <= time.time() or not db.execute(
            "SELECT 1 FROM admins WHERE id=? AND is_enabled", (uid,)).fetchone():
        raise HTTPException(401, "请登录管理员账户")
    return uid


class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=8, max_length=256)


def digest(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()


@router.get("/setup")
def setup(db=Depends(database)):
    return {"first": not db.execute("SELECT 1 FROM admins").fetchone()}


@router.post("/login")
def login(body: Credentials, request: Request, response: Response, db=Depends(database)):
    username = body.username.strip()
    if not username:
        raise HTTPException(422, "请输入用户名")
    if not db.execute("SELECT 1 FROM admins").fetchone():
        if request.client.host not in ("127.0.0.1", "::1"):
            raise HTTPException(403, "首次设置仅允许从本机访问")
        salt = secrets.token_hex(16)
        db.execute("INSERT INTO admins(username,password_hash,role) VALUES (?,?,'admin')",
                   (username, salt + ":" + digest(body.password, salt)))
    user = db.execute("SELECT * FROM admins WHERE username=? AND is_enabled", (username,)).fetchone()
    if not user:
        raise HTTPException(401, "用户名或密码错误")
    salt, expected = user["password_hash"].split(":")
    if not secrets.compare_digest(digest(body.password, salt), expected):
        raise HTTPException(401, "用户名或密码错误")
    token = secrets.token_urlsafe(32)
    sessions[token] = user["id"], time.time() + 28800
    response.set_cookie("ark", token, httponly=True, samesite="strict", max_age=28800, path="/api/admin")
    db.execute(f"UPDATE admins SET last_login_at={NOW} WHERE id=?", (user["id"],))
    return {"username": username}


@router.post("/logout")
def logout(request: Request, response: Response, db=Depends(database)):
    sessions.pop(request.cookies.get("ark"), None)
    response.delete_cookie("ark", path="/api/admin")


def records(db, kind):
    items = {}
    for row in db.execute(f"SELECT * FROM {kind} ORDER BY id"):
        item = dict(row)
        if kind == "builds":
            item["assist_operators"] = json.loads(item["assist_operators"])
            for key in (ARRAYS.keys() | GUIDE_FIELDS.keys()) & item.keys():
                item[key] = json.loads(item[key])
            for stage in item["stages"]:
                stage.setdefault("assist_operators", [])
        if kind == "operators":
            item["covenant_ids"] = []
        items[item["id"]] = item
    if kind == "operators":
        for op, cov in db.execute("SELECT * FROM operator_covenants ORDER BY covenant_id"):
            items[op]["covenant_ids"].append(cov)
    return items


def draft(db):
    return db.execute("SELECT * FROM versions WHERE status='draft' ORDER BY id LIMIT 1").fetchone()


def changes(db, version):
    if not version:
        return []
    return [dict(r) for r in db.execute("SELECT * FROM version_changes WHERE version_id=? ORDER BY id",
                                        (version["id"],))]


@router.get("/state")
def state(uid=Depends(identity), db=Depends(database)):
    version = draft(db)
    return {"system": system_info(db),
            **{kind: list(records(db, kind).values()) for kind in (*CATALOG, "builds")},
            "assist_operators": [dict(r) for r in db.execute(
                "SELECT id,name,icon_path,profession,1 AS is_enabled FROM available_assists ORDER BY id")],
            "operator_catalog": [dict(r) for r in db.execute("SELECT id,name FROM operator_catalog ORDER BY id")],
            "version": dict(version) if version else None, "changes": changes(db, version),
            "history": [dict(r) for r in db.execute(
                "SELECT * FROM versions WHERE status='published' ORDER BY id DESC LIMIT 20")]}


class CovenantTarget(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    covenant_id: int
    count: int = Field(gt=0)


class Stage(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1)
    start_round: int | None = Field(default=None, ge=1, le=15)
    end_round: int | None = Field(default=None, ge=1, le=15)
    recommended_level: int | None = Field(default=None, ge=1, le=6)
    operators: list[int] = Field(default_factory=list)
    assist_operators: list[int] = Field(default_factory=list)
    core_operators: list[int] = Field(default_factory=list)
    description: str = ""


GUIDE_FIELDS = {"covenant_targets": CovenantTarget, "stages": Stage}


def validate_guide(db, key, value, enabled):
    targets = key == "covenant_targets"
    label = "盟约目标" if targets else "阶段"
    if not isinstance(value, list):
        raise HTTPException(422, f"{label}应为数组")
    if not value:
        return []
    table = "covenants" if targets else "operators"
    available = {r[0] for r in db.execute(f"SELECT id FROM {table} WHERE is_enabled OR ?", (not enabled,))}
    seen = set()
    result = []
    for index, raw in enumerate(value, 1):
        try:
            item = GUIDE_FIELDS[key].model_validate(raw)
        except ValidationError as exc:
            hint = "请选择盟约并填写正整数人数" if targets else "请检查名称、回合（1–15）、商店等级（1–6）和干员"
            raise HTTPException(422, f"第 {index} 个{label}格式有误，{hint}") from exc
        if targets:
            if item.covenant_id in seen or item.covenant_id not in available:
                raise HTTPException(422, f"第 {index} 个目标盟约重复、不存在或已停用")
            seen.add(item.covenant_id)
        else:
            if item.start_round and item.end_round and item.start_round > item.end_round:
                raise HTTPException(422, f"阶段「{item.name}」的结束回合不能早于起始回合")
            item.assist_operators = list(dict.fromkeys(item.assist_operators))
            item.operators = list(dict.fromkeys(item.operators))
            item.core_operators = list(dict.fromkeys(item.core_operators))
            if not set(item.operators) <= available:
                raise HTTPException(422, f"阶段「{item.name}」含不存在或已停用的干员")
            if not set(item.core_operators) <= set(item.operators):
                raise HTTPException(422, f"阶段「{item.name}」的核心干员必须在上场阵容中")
        result.append(item.model_dump())
    return result


def validate(db, kind, values, original=None):
    fields = {r["name"]: r for r in db.execute(f"PRAGMA table_info({kind})")
              if r["name"] not in ("id", "uuid", "created_at", "updated_at")}
    if kind == "operators":
        fields["covenant_ids"] = None
    if values.keys() - fields.keys():
        raise HTTPException(422, "包含未知字段")
    result = {}
    for key, col in fields.items():
        value = values.get(key, (original or {}).get(key))
        if key in ("recommended_covenants", "recommended_equipment") and key not in values and not original:
            value = []
        if key == "assist_operators":
            if key not in values and not original:
                value = []
            if not isinstance(value, list) or any(type(x) is not int for x in value):
                raise HTTPException(422, "请选择有效外援")
            value = list(dict.fromkeys(value))
        elif key in GUIDE_FIELDS:
            if key not in values and not original:
                value = []
            value = validate_guide(db, key, value, values.get("is_enabled", (original or {}).get("is_enabled", 1)))
        elif key in ARRAYS:
            if not isinstance(value, list) or any(type(x) is not int for x in value):
                raise HTTPException(422, "请选择有效条目")
            value = list(dict.fromkeys(value))
            if key == "covenant_ids" and not value:
                raise HTTPException(422, "请至少选择一个盟约")
            for x in value:
                row = db.execute(f"SELECT is_enabled FROM {ARRAYS[key]} WHERE id=?", (x,)).fetchone()
                if not row or (kind == "builds" and values.get("is_enabled", 1) and not row[0]):
                    raise HTTPException(422, "引用不存在或已停用，请检查选择")
        else:
            if isinstance(value, str):
                value = value.strip() or None
            if value is None and col["notnull"]:
                raise HTTPException(422, f"请填写必填项 {key}")
            if value is not None and type(value) is not (int if col["type"] == "INTEGER" else str):
                raise HTTPException(422, f"字段类型错误 {key}")
            if key.endswith("icon_path") and value:
                path = (ROOT / "assets" / value).resolve()
                if Path(value).is_absolute() or not path.is_relative_to((ROOT / "assets").resolve()) or not path.is_file():
                    raise HTTPException(422, "请使用 assets 下已存在的相对图标路径")
            if key == "source_url" and value:
                if urlsplit(value).scheme not in ("http", "https") or not urlsplit(value).hostname:
                    raise HTTPException(422, "来源链接须为 HTTP 或 HTTPS")
        result[key] = value
    if kind == "builds" and set(result["required_covenants"]).intersection(result["recommended_covenants"]):
        raise HTTPException(422, "同一盟约不能同时设为必需和推荐")
    if kind == "builds":
        assists = set(result["assist_operators"])
        for stage in result["stages"]:
            assists.update(stage["assist_operators"])
        if assists and not assists <= {r[0] for r in db.execute("SELECT id FROM available_assists")}:
            raise HTTPException(422, "外援不存在或已是启用的局内干员，请检查玩法及阶段外援")
        selected = set(result["required_covenants"]) | set(result["recommended_covenants"])
        if any(t["covenant_id"] not in selected for t in result["covenant_targets"]):
            raise HTTPException(422, "只能为已选择的必需盟约或推荐盟约填写目标人数")
    if kind == "operators":
        match = db.execute("SELECT id FROM operator_catalog WHERE name=?", (result["name"],)).fetchone()
        if match:
            result["catalog_id"] = match[0]
        elif result["catalog_id"] is not None and not db.execute(
                "SELECT 1 FROM operator_catalog WHERE id=?", (result["catalog_id"],)).fetchone():
            raise HTTPException(422, "关联干员不存在")
    return result


def encode(value):
    return json.dumps(value, ensure_ascii=False) if value is not None else None


def apply(db, uid, kind, original, values, version_id=None, *, source="manual"):
    data = {k: encode(v) if isinstance(v, list) else v for k, v in values.items() if k != "covenant_ids"}
    if original:
        item_id = original["id"]
        fields = ", ".join(f"{k}=:{k}" for k in data)
        db.execute(f"UPDATE {kind} SET {fields},updated_at={NOW} WHERE id=:id", dict(data, id=item_id))
    else:
        columns = ",".join(data)
        params = ",".join(":" + k for k in data)
        item_id = db.execute(f"INSERT INTO {kind} ({columns}) VALUES ({params})", data).lastrowid
    if kind == "operators":
        db.execute("DELETE FROM operator_covenants WHERE operator_id=?", (item_id,))
        db.executemany("INSERT INTO operator_covenants VALUES (?,?)",
                       [(item_id, x) for x in values["covenant_ids"]])
    db.execute("""INSERT INTO change_logs
        (version_id,admin_id,entity_type,entity_id,action,before_data,after_data,source)
        VALUES (?,?,?,?,?,?,?,?)""",
        (version_id, uid, kind, item_id, "update" if original else "create", encode(original), encode(values), source))
    return item_id


class BuildStatus(BaseModel):
    ids: list[StrictInt] = Field(min_length=1)
    enabled: StrictBool


@router.post("/builds/status")
def set_build_status(body: BuildStatus, uid=Depends(identity), db=Depends(database)):
    builds = records(db, "builds")
    pending = []
    for item_id in dict.fromkeys(body.ids):
        original = builds.get(item_id)
        if not original:
            raise HTTPException(404, f"玩法 #{item_id} 不存在，请刷新列表")
        if original["is_enabled"] == body.enabled:
            continue
        # 下架含失效引用的旧玩法也要可行。重新启用前逐条检查。
        if body.enabled:
            try:
                validate(db, "builds", {"is_enabled": 1}, original)
            except HTTPException as exc:
                raise HTTPException(422, f"「{original['name']}」{exc.detail}，本次未启用任何玩法") from exc
        pending.append(original)
    for original in pending:
        db.execute(f"UPDATE builds SET is_enabled=?, updated_at={NOW} WHERE id=?",
                   (int(body.enabled), original["id"]))
        after = dict(original, is_enabled=int(body.enabled))
        db.execute("""INSERT INTO change_logs
            (admin_id,entity_type,entity_id,action,before_data,after_data,source)
            VALUES (?,'builds',?,'update',?,?,'manual')""",
            (uid, original["id"], encode(original), encode(after)))
    return {"changed": len(pending)}


class Edit(BaseModel):
    id: int | None = None
    change_id: int | None = None
    values: dict


@router.post("/save/{kind}")
def save(kind: str, edit: Edit, uid=Depends(identity), db=Depends(database)):
    if kind not in (*CATALOG, "builds"):
        raise HTTPException(404)
    before = records(db, kind).get(edit.id)
    if edit.id is not None and not before:
        raise HTTPException(404, "记录不存在")
    values = validate(db, kind, edit.values, before)
    if kind == "builds":
        return {"id": apply(db, uid, kind, before, values)}
    version = draft(db)
    if not version:
        code = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
        db.execute("INSERT INTO versions(version_code,title,created_by) VALUES (?,'基础数据更新',?)", (code, uid))
        version = draft(db)
    for change in changes(db, version):
        if change["entity_type"] == kind and change["entity_id"] == edit.id and (
                before or change["id"] == edit.change_id):
            db.execute(f"UPDATE version_changes SET after_data=?,updated_at={NOW} WHERE id=?",
                       (encode(values), change["id"]))
            return {"id": change["id"]}
    if edit.change_id:
        raise HTTPException(409, "草稿已变化，请刷新")
    cur = db.execute("""INSERT INTO version_changes
        (version_id,entity_type,entity_id,action,before_data,after_data) VALUES (?,?,?,?,?,?)""",
        (version["id"], kind, edit.id, "update" if before else "create", encode(before), encode(values)))
    return {"id": cur.lastrowid}


@router.delete("/changes/{change_id}")
def revoke(change_id: int, uid=Depends(identity), db=Depends(database)):
    db.execute("DELETE FROM version_changes WHERE id=?", (change_id,))


class Publish(BaseModel):
    version_id: int
    title: str = Field(min_length=1, max_length=100)


@router.post("/publish")
def publish(body: Publish, uid=Depends(identity), db=Depends(database)):
    version = draft(db)
    pending = changes(db, version)
    if not pending or version["id"] != body.version_id or not body.title.strip():
        raise HTTPException(409, "请检查版本名称和草稿状态")
    folder = ROOT / "data/backups"
    folder.mkdir(exist_ok=True)
    target = folder / f"before-publish-{body.version_id}-{time.time_ns()}.db"
    with closing(connect()) as source, closing(sqlite3.connect(target)) as backup:
        source.backup(backup)
    for change in pending:
        kind = change["entity_type"]
        before = records(db, kind).get(change["entity_id"])
        if encode(before) != change["before_data"]:
            raise HTTPException(409, "原始记录已变更，请核对草稿")
        values = validate(db, kind, json.loads(change["after_data"]), before)
        apply(db, uid, kind, before, values, body.version_id)
    db.execute(f"UPDATE versions SET title=?, status='published',published_at={NOW} WHERE id=?",
               (body.title.strip(), body.version_id))
    return {"published": len(pending)}
