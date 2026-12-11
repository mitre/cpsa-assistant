-- © 2026 The MITRE Corporation. All Rights Reserved.

CREATE TABLE IF NOT EXISTS no_run_protocols (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    file_name TEXT,
    defprotocol TEXT NOT NULL,
    defgoal TEXT NOT NULL,

    error TEXT NOT NULL,
    error_type TEXT,

    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

