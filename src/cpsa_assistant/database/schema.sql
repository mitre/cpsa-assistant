-- © 2026 The MITRE Corporation. All Rights Reserved.

-- Shared protocol, query, and suggestion schema for training and evaluation.

CREATE TABLE IF NOT EXISTS protocols (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        defprotocol TEXT NOT NULL UNIQUE,
        augmented_from TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        defprotocol_hash TEXT UNIQUE
    );

CREATE TABLE IF NOT EXISTS queries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        protocol_id INTEGER NOT NULL,
        defgoal TEXT NOT NULL,
        goal_type TEXT,
        shapes TEXT,
        cpsa_analysis TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

        FOREIGN KEY (protocol_id) REFERENCES protocols(id) ON DELETE CASCADE,
        UNIQUE(protocol_id, defgoal)
    );

CREATE TABLE IF NOT EXISTS suggestions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        query_id INTEGER NOT NULL,
        modify_protocol TEXT NOT NULL,
        type TEXT NOT NULL,
        rationale TEXT,
        reward REAL,
        score REAL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

        FOREIGN KEY (query_id) REFERENCES queries(id) ON DELETE CASCADE,
        UNIQUE(query_id, modify_protocol)
    );
