ALTER TABLE builds ADD COLUMN recommended_covenants TEXT NOT NULL DEFAULT '[]'
    CHECK (json_valid(recommended_covenants) AND json_type(recommended_covenants) = 'array');

PRAGMA user_version = 3;
