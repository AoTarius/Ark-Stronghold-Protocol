CREATE TABLE operators (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE CHECK (trim(name) <> ''),
    icon_path TEXT NOT NULL,
    source_url TEXT,
    profession TEXT NOT NULL,
    tier INTEGER NOT NULL CHECK (tier BETWEEN 1 AND 6),
    trait_type TEXT NOT NULL,
    trait_icon_path TEXT NOT NULL,
    trait_description TEXT NOT NULL,
    trait_enhanced TEXT,
    is_enabled INTEGER NOT NULL DEFAULT 1 CHECK (is_enabled IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE covenants (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE CHECK (trim(name) <> ''),
    icon_path TEXT NOT NULL,
    source_url TEXT,
    type TEXT NOT NULL CHECK (type IN ('core', 'secondary')),
    activation_count INTEGER NOT NULL CHECK (activation_count > 0),
    description TEXT NOT NULL,
    extra_description TEXT,
    is_bannable INTEGER NOT NULL DEFAULT 1 CHECK (is_bannable IN (0, 1)),
    sort_order INTEGER NOT NULL DEFAULT 0,
    is_enabled INTEGER NOT NULL DEFAULT 1 CHECK (is_enabled IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE strategies (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE CHECK (trim(name) <> ''),
    icon_path TEXT NOT NULL,
    source_url TEXT,
    category TEXT NOT NULL CHECK (category IN ('general', 'covenant')),
    initial_hp INTEGER NOT NULL CHECK (initial_hp > 0),
    command_name TEXT NOT NULL,
    command_type TEXT NOT NULL CHECK (command_type IN ('被动效果','拖拽使用','点击使用')),
    command_cost INTEGER CHECK (command_cost >= 0),
    description TEXT NOT NULL,
    unlock_condition TEXT,
    notes TEXT,
    is_enabled INTEGER NOT NULL DEFAULT 1 CHECK (is_enabled IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE operator_covenants (
    operator_id INTEGER NOT NULL REFERENCES operators(id),
    covenant_id INTEGER NOT NULL REFERENCES covenants(id),
    PRIMARY KEY (operator_id, covenant_id)
);
CREATE INDEX by_covenant ON operator_covenants(covenant_id, operator_id);

CREATE TABLE builds (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL CHECK (trim(name) <> ''),
    required_covenants TEXT NOT NULL DEFAULT '[]'
        CHECK (json_valid(required_covenants) AND json_type(required_covenants)='array'),
    required_operators TEXT NOT NULL DEFAULT '[]'
        CHECK (json_valid(required_operators) AND json_type(required_operators)='array'),
    recommended_strategies TEXT NOT NULL DEFAULT '[]'
        CHECK (json_valid(recommended_strategies) AND json_type(recommended_strategies)='array'),
    description TEXT,
    notes TEXT,
    source_platform TEXT,
    source_url TEXT,
    is_enabled INTEGER NOT NULL DEFAULT 1 CHECK (is_enabled IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE admins (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    nickname TEXT,
    role TEXT NOT NULL,
    is_enabled INTEGER NOT NULL DEFAULT 1 CHECK (is_enabled IN (0, 1)),
    last_login_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE versions (
    id INTEGER PRIMARY KEY,
    version_code TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    description TEXT,
    source_url TEXT,
    status TEXT NOT NULL DEFAULT 'draft',
    published_at TEXT,
    created_by INTEGER REFERENCES admins(id),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE change_logs (
    id INTEGER PRIMARY KEY,
    version_id INTEGER REFERENCES versions(id),
    admin_id INTEGER REFERENCES admins(id),
    entity_type TEXT NOT NULL,
    entity_id INTEGER NOT NULL,
    action TEXT NOT NULL,
    before_data TEXT CHECK (json_valid(before_data)),
    after_data TEXT CHECK (json_valid(after_data)),
    reason TEXT,
    source TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
PRAGMA user_version = 1;
