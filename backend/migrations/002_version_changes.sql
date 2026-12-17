CREATE TABLE version_changes (
    id INTEGER PRIMARY KEY,
    version_id INTEGER NOT NULL REFERENCES versions(id),
    entity_type TEXT NOT NULL CHECK (entity_type IN ('operators','covenants','strategies')),
    entity_id INTEGER,
    action TEXT NOT NULL CHECK (action IN ('create','update')),
    before_data TEXT CHECK (before_data IS NULL OR
        (json_valid(before_data) AND json_type(before_data) = 'object')),
    after_data TEXT NOT NULL CHECK (json_valid(after_data) AND json_type(after_data) = 'object'),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    CHECK (
        (action = 'create' AND entity_id IS NULL AND before_data IS NULL)
        OR (action = 'update' AND entity_id IS NOT NULL AND entity_id > 0 AND before_data IS NOT NULL)
    ),
    -- SQLite 允许多个 NULL，因此一个草稿可以新增多条同类记录。
    UNIQUE (version_id, entity_type, entity_id)
);

CREATE TRIGGER draft_insert_only
BEFORE INSERT ON version_changes
WHEN (SELECT status FROM versions WHERE id = NEW.version_id) IS NOT 'draft'
BEGIN
    SELECT RAISE(ABORT, 'Changes require a draft version');
END;

CREATE TRIGGER draft_edit_only
BEFORE UPDATE ON version_changes
WHEN (SELECT status FROM versions WHERE id = OLD.version_id) IS NOT 'draft'
    OR NEW.version_id IS NOT OLD.version_id
    OR NEW.entity_type IS NOT OLD.entity_type
    OR NEW.entity_id IS NOT OLD.entity_id
    OR NEW.before_data IS NOT OLD.before_data
BEGIN
    SELECT RAISE(ABORT, 'Only draft content can be edited');
END;

CREATE TRIGGER draft_revoke_only
BEFORE DELETE ON version_changes
WHEN (SELECT status FROM versions WHERE id = OLD.version_id) IS NOT 'draft'
BEGIN
    SELECT RAISE(ABORT, 'Only draft changes can be revoked');
END;

CREATE TRIGGER prevent_reopen_published_version
BEFORE UPDATE OF status ON versions
WHEN OLD.status = 'published' AND NEW.status <> OLD.status
BEGIN
    SELECT RAISE(ABORT, 'Published versions cannot be reopened');
END;

PRAGMA user_version = 2;
