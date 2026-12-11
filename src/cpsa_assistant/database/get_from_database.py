# © 2026 The MITRE Corporation. All Rights Reserved.

import sqlite3
import json
import pathlib
from typing import Dict, List, Optional, Tuple
import random
import itertools
from collections import defaultdict


from cpsa_assistant.common.interleaving_provenance import get_augmented_from

from cpsa_assistant.common.state import ModifyProtocol, ProtocolState, ShapeState, DiffVar, SuggestionState, GoalState, ProtocolScoringState


def fetch_protocols_queries_suggestions(
    db_path: str | pathlib.Path,
    requirement: Optional[str] = None
):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    query = """
        SELECT
            p.id AS protocol_id,
            p.name AS protocol_name,
            p.defprotocol,
            p.augmented_from,

            q.id AS query_id,
            q.defgoal,
            q.goal_type,
            q.shapes,
            q.cpsa_analysis,

            s.id AS suggestion_id,
            s.modify_protocol,
            s.type,
            s.rationale,
            s.reward,
            s.score
        FROM suggestions s
        JOIN queries q ON s.query_id = q.id
        JOIN protocols p ON q.protocol_id = p.id
    """

    if requirement:
        query += f"\n        WHERE {requirement}"

    cur.execute(query)

    rows = cur.fetchall()

    # ----------------------------
    # containers
    # ----------------------------
    protocols_map: Dict[int, ProtocolState] = {}
    goals_map: Dict[int, GoalState] = {}

    for row in rows:

        # =========================================================
        # 1. PROTOCOL
        # =========================================================
        pid = row["protocol_id"]

        if pid not in protocols_map:
            protocols_map[pid] = ProtocolState(
                file_name=row["protocol_name"],
                defprotocol=row["defprotocol"],
                augmented_from=row["augmented_from"],
                goals=[]
            )

        protocol = protocols_map[pid]

        # =========================================================
        # 2. SHAPES (belong to QUERY → goal-level)
        # =========================================================
        shapes_list = []
        if row["shapes"]:
            shapes_json = json.loads(row["shapes"])

            for shape in shapes_json:
                diff_vars_list = []

                for dv in shape.get("diff_vars", []):
                    role = dv.get("role")
                    values = dv.get("values", {})

                    # normalize list → dict
                    if isinstance(values, list):
                        values = {"_list": values}

                    elif values is None:
                        values = {}

                    elif not isinstance(values, dict):
                        raise ValueError(f"Unexpected values type: {type(values)}")

                    diff_vars_list.append(
                        DiffVar(role=role, values=values)
                    )

                shapes_list.append(
                    ShapeState(
                        must_exist_roles=shape.get("must_exist_roles", []),
                        message_flow=shape.get("message_flow", []),
                        diff_vars=diff_vars_list,
                        goal_not_satisfied=shape.get("goal_not_satisfied", "")
                    )
                )

        # =========================================================
        # 3. GOAL (QUERY LEVEL)
        # =========================================================
        qid = row["query_id"]

        if qid not in goals_map:
            goal = GoalState(
                defgoal=row["defgoal"],
                goal_type=row["goal_type"] or "",
                shapes=shapes_list,
                cpsa_analysis=row["cpsa_analysis"] or "",
                suggestions=[]
            )
            goal.query_id = qid

            goals_map[qid] = goal
            protocol.goals.append(goal)

        else:
            goal = goals_map[qid]

        # =========================================================
        # 4. SUGGESTION (optional LEFT JOIN → may be NULL)
        # =========================================================
        if row["suggestion_id"] is not None:

            mods = []
            if row["modify_protocol"]:
                mods_db = json.loads(row["modify_protocol"])
                for mod in mods_db:
                    mods.append(ModifyProtocol.from_dict(mod))

            suggestion = SuggestionState(
                suggestion_type=row["type"] or "",
                rationale=row["rationale"] or "",
                protocol_modifications=mods
            )
            suggestion.suggestion_id = row["suggestion_id"]
            suggestion.reward = row["reward"]
            suggestion.score = row["score"]

            goal.suggestions.append(suggestion)

    conn.close()


    return list(protocols_map.values())


def fetch_protocols_queries_suggestions_with_score_reward_1(
    db_path: pathlib.Path
):
    return fetch_protocols_queries_suggestions(
        db_path,
        requirement="s.reward = 1 AND s.score = 1"
    )


def get_prompting_states_from_protocols(
    protocols: List[ProtocolState]
) -> List[ProtocolScoringState]:
    """
    Convert ProtocolState objects into ProtocolScoringState objects
    (one per goal, ignoring suggestions).
    """

    scoring_states: List[ProtocolScoringState] = []

    for protocol in protocols:
        for goal in protocol.goals:

            pss = ProtocolScoringState.from_goal(
                defprotocol=protocol.defprotocol,
                augmented_from=protocol.augmented_from,
                goal=goal
            )

            scoring_states.append(pss)


    return scoring_states


def sample_and_split_protocol_scoring_states(
    data: List["ProtocolScoringState"],
    X: int,
    train_ratio: float = 0.8,
    seed: int = 42
) -> Tuple[List["ProtocolScoringState"], List["ProtocolScoringState"]]:
    """
    1. Buckets data by unordered augmented_from pairs over ALLOWED
    2. Uniformly samples X items across those buckets
    3. Splits into train/test by ratio
    """

    random.seed(seed)

    ALLOWED = [
        "ns", "paywave", "blanchet", "xh", "hd",
        "signal", "pkinit", "skinit_var", "ns_hash"
    ]

    # ----------------------------
    # Step 1: build theoretical pair space
    # ----------------------------
    ALL_BUCKETS = {
        tuple(sorted(pair))
        for pair in itertools.combinations(ALLOWED, 2)
    }

    # ----------------------------
    # Step 2: normalize pair
    # ----------------------------
    def normalize_pair(a: str):
        items = a.strip("[]").replace(" ", "").split(",")
        return tuple(sorted(items))

    # ----------------------------
    # Step 3: bucket items
    # ----------------------------
    bucket_to_items = defaultdict(list)

    for item in data:
        pair = normalize_pair(item.augmented_from)

        if pair in ALL_BUCKETS:
            bucket_to_items[pair].append(item)

    buckets = list(bucket_to_items.keys())

    if not buckets:
        return [], []

    # ----------------------------
    # Step 4: uniform sampling across buckets
    # ----------------------------
    k_per_bucket = max(1, X // len(buckets))

    sampled = []

    for b in buckets:
        items = bucket_to_items[b]
        random.shuffle(items)
        sampled.extend(items[:k_per_bucket])

    # ----------------------------
    # Step 5: fill remainder if needed
    # ----------------------------
    if len(sampled) < X:
        remaining = [x for x in data if x not in sampled]
        random.shuffle(remaining)
        sampled.extend(remaining[: X - len(sampled)])

    sampled = sampled[:X]

    # ----------------------------
    # Step 6: train/test split
    # ----------------------------
    random.shuffle(sampled)

    split_idx = int(len(sampled) * train_ratio)

    train = sampled[:split_idx]
    test = sampled[split_idx:]

    return train, test


def sample_protocol_scoring_states_augmentations(
    data: List["ProtocolScoringState"],
    sample_number: int = 6,
    seed: int = 26
) -> List["ProtocolScoringState"]:
    """Sample up to ``sample_number`` scoring states per augmentation source.

    ``augmented_from`` is the bucket key. This retains every source value
    rather than limiting sampling to a predefined set of protocol pairs. A
    bucket smaller than ``sample_number`` contributes all of its entries.
    """
    if sample_number < 0:
        raise ValueError("sample_number must be non-negative")

    rng = random.Random(seed)
    bucket_to_items = defaultdict(list)

    for item in data:
        bucket_to_items[item.augmented_from].append(item)

    sampled = []
    for items in bucket_to_items.values():
        sampled.extend(rng.sample(items, min(sample_number, len(items))))

    return sampled

def sample_protocol_scoring_states(
        data: List["ProtocolScoringState"],    
        sample_number: int = 6,
        seed: int = 26
        ) -> List["ProtocolScoringState"]:    

    random.seed(seed)
    ALLOWED = [
        "ns", "paywave", "blanchet", "xh", "hd",       
        "signal", "pkinit", "skinit_var", "ns_hash"    
        ]
    ALL_BUCKETS = {
               tuple(sorted(pair))
                for pair in itertools.combinations(ALLOWED, 2)
                }

    def normalize_pair(a: str):
        items = a.strip("[]").replace(" ", "").split(",")        
        return tuple(sorted(items))

    bucket_to_items = defaultdict(list)
    for item in data:
        pair = normalize_pair(item.augmented_from)
        if pair in ALL_BUCKETS:
            bucket_to_items[pair].append(item)
    buckets = list(bucket_to_items.keys())
    if not buckets:
        return [], []
    test = []
    for b in buckets:
        items = bucket_to_items[b]
        random.shuffle(items)
        test.extend(random.sample(items, sample_number))
    return test


if __name__ == "__main__":
    from cpsa_assistant.model_io.config import get_database_path
    from cpsa_assistant.model_io.specs import DatabaseSpec

    # Load eligible examples from the configured interleavings database and sample them.
    db_path = get_database_path(DatabaseSpec.INTERLEAVINGS)
    protocols = fetch_protocols_queries_suggestions_with_score_reward_1(db_path)
    scoring_states = get_prompting_states_from_protocols(protocols)
    train, test = sample_and_split_protocol_scoring_states(scoring_states, 100)

    print(len(train), len(test))
    print(train[0])
