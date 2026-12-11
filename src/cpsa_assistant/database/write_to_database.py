# © 2026 The MITRE Corporation. All Rights Reserved.

import sqlite3
import json

from cpsa_assistant.common.state import ProtocolState


def write_protocol_states(db_path: str, protocols: list[ProtocolState]):
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()

    for protocol in protocols:

        # =========================================================
        # 1. INSERT PROTOCOL (ignore if exists)
        # =========================================================
        cur.execute("""
            INSERT OR IGNORE INTO protocols (name, defprotocol, augmented_from)
            VALUES (?, ?, ?)
        """, (protocol.file_name, protocol.defprotocol, protocol.augmented_from))

        # get protocol_id
        cur.execute("""
            SELECT id FROM protocols WHERE defprotocol = ?
        """, (protocol.defprotocol,))
        protocol_id = cur.fetchone()[0]

        # =========================================================
        # 2. LOOP GOALS
        # =========================================================
        for goal in protocol.goals:

            shapes_json = json.dumps([s.to_dict() for s in goal.shapes]) if goal.shapes else None

            # insert goal (query)
            cur.execute("""
                INSERT OR IGNORE INTO queries (protocol_id, defgoal, goal_type, shapes, cpsa_analysis)
                VALUES (?, ?, ?, ?, ?)
            """, (
                protocol_id,
                goal.defgoal,
                goal.goal_type,
                shapes_json,
                goal.cpsa_analysis or None
            ))

            # get query_id
            cur.execute("""
                SELECT id FROM queries
                WHERE protocol_id = ? AND defgoal = ?
            """, (protocol_id, goal.defgoal))

            query_id = cur.fetchone()[0]

            # Fill missing analysis when resuming a partially saved goal.
            cur.execute("""
                UPDATE queries SET
                    goal_type = COALESCE(NULLIF(goal_type, ''), ?),
                    shapes = COALESCE(shapes, ?),
                    cpsa_analysis = COALESCE(NULLIF(cpsa_analysis, ''), ?)
                WHERE id = ?
            """, (goal.goal_type, shapes_json, goal.cpsa_analysis or None, query_id))

            # =========================================================
            # 3. LOOP SUGGESTIONS
            # =========================================================
            for suggestion in goal.suggestions:

                mods_json = json.dumps([
                    {
                        "role": m.role,
                        "message_locn": m.message_locn,
                        "modified_message": m.modified_message
                    }
                    for m in suggestion.protocol_modifications
                ])

                cur.execute("""
                    INSERT INTO suggestions (
                        query_id,
                        modify_protocol,
                        type,
                        rationale,
                        reward,
                        score
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(query_id, modify_protocol) DO UPDATE SET
                        reward = COALESCE(suggestions.reward, excluded.reward),
                        score = COALESCE(suggestions.score, excluded.score)
                """, (
                    query_id,
                    mods_json,
                    suggestion.suggestion_type,
                    suggestion.rationale,
                    suggestion.reward,
                    suggestion.score
                ))

    conn.commit()
    conn.close()

def write_score_reward_shapes(
        conn, 
        suggestion_id, 
        query_id, 
        score, 
        reward, 
        orig_analysis
    ):
    cur = conn.cursor()

    shapes_json = json.dumps([shape.to_dict() for shape in orig_analysis.shapes])

    cur.execute("""
        UPDATE suggestions
        SET reward = ?, score = ?
        WHERE id = ?
    """, (reward, score, suggestion_id))

    cur.execute("""
        UPDATE queries
        SET goal_type = ?, shapes = ?, cpsa_analysis = ?
        WHERE id = ?
    """, (orig_analysis.goal_type, shapes_json, orig_analysis.cpsa_analysis, query_id))
