# © 2026 The MITRE Corporation. All Rights Reserved.

import re

def flatten_cats(expr, top=True):
    """
    Recursively flatten ['cat', ...] expressions.

    - Nested cats are spliced into their parent list.
    - The outermost call returns a list.
    """

    if not isinstance(expr, list):
        return expr

    # If this list is a cat expression
    if expr and expr[0] == 'cat':
        result = []
        for item in expr[1:]:
            flattened = flatten_cats(item, top=False)

            if isinstance(flattened, list) and item and item[0] == 'cat':
                result.extend(flattened)
            else:
                result.append(flattened)

        return result if top else result

    # Normal list
    result = []
    for item in expr:
        flattened = flatten_cats(item, top=False)

        if isinstance(flattened, list) and item != flattened and isinstance(item, list) and item and item[0] == 'cat':
            result.extend(flattened)
        else:
            result.append(flattened)

    return result

def normalize(expr):
    return flatten_cats(expr)


def enc_plaintext(node):
    """
    Given an enc node like:
      ['enc', plaintext..., key]
    return the plaintext part normalized with cat flattening.
    """
    plaintext = node[1:-1]
    if len(plaintext) == 1:
        return normalize(plaintext[0])
    return normalize(['cat', *plaintext])

def contains_added_enc(old_msg, new_msg):
    """
    True if new_msg contains a subtree that matches old_msg, allowing:
      - cat flattening
      - an added enc wrapper around any matched subterm
    """

    def norm(x):
        return flatten_cats(x)

    def is_enc(x):
        return isinstance(x, list) and len(x) >= 3 and x[0] == "enc"

    def enc_plaintext(x):
        # x is an enc node: ['enc', p1, p2, ..., key]
        parts = x[1:-1]
        if len(parts) == 1:
            return parts[0]
        return parts

    def matches(old, new):
        old = norm(old)
        new = norm(new)

        # Exact match
        if old == new:
            return True

        # Allow new to add an enc wrapper around something old matched
        if is_enc(new):
            plain = enc_plaintext(new)

            # If old is not enc, it can match the plaintext inside enc
            if not is_enc(old) and matches(old, plain):
                return True

            # If both are enc, match structurally:
            # same key, and each plaintext component may itself be wrapped in enc
            if is_enc(old):
                if old[-1] != new[-1]:
                    return False

                old_parts = old[1:-1]
                new_parts = new[1:-1]

                if len(old_parts) != len(new_parts):
                    return False

                return all(matches(o, n) for o, n in zip(old_parts, new_parts))

        # Compare ordinary lists structurally
        if isinstance(old, list) and isinstance(new, list):
            if len(old) != len(new):
                return False
            return all(matches(o, n) for o, n in zip(old, new))

        return False

    def walk(node):
        if matches(old_msg, node):
            return True

        if isinstance(node, list):
            return any(walk(child) for child in node)

        return False

    return walk(norm(new_msg))

def find_added_elements(l1, l2):
    """
    Returns all elements in l2 that are added relative to l1.
    Handles nested lists recursively and preserves nested structure.
    """
    def helper(a, b):
        diffs = []

        # If both are equal, no diff
        if a == b:
            return diffs

        # If one is not a list, treat b as added if different
        if not isinstance(a, list) or not isinstance(b, list):
            if a != b:
                diffs.append(b)
            return diffs

        # Both are lists → compare element-wise
        len_a, len_b = len(a), len(b)
        i = j = 0

        while j < len_b:
            if i < len_a:
                ai, bj = a[i], b[j]

                if ai == bj:
                    i += 1
                    j += 1
                    continue

                if isinstance(ai, list) and isinstance(bj, list):

                    # If ai appears later in b, then bj is an inserted list
                    if ai in b[j+1:]:
                        diffs.append(bj)
                        j += 1
                        continue

                    # Otherwise they correspond → recurse
                    diffs.extend(helper(ai, bj))
                    i += 1
                    j += 1
                    continue

                if isinstance(ai, list) and not isinstance(bj, list):
                    diffs.append(bj)
                    j += 1
                    continue

                if not isinstance(ai, list) and isinstance(bj, list):
                    diffs.append(helper([], bj))
                    j += 1
                    continue

                # both atomic and different
                diffs.append(bj)
                j += 1
            else:
                # a exhausted → all remaining b are new
                bj = b[j]
                if isinstance(bj, list):
                    diffs.append(helper([], bj))
                else:
                    diffs.append(bj)
                j += 1

        return diffs
    
    l1 = flatten_cats(l1)
    l2 = flatten_cats(l2)

    return helper(l1, l2)

def flatten_cat(expr):
    """
    Flatten a cat expression into a list of top-level terms.
    """
    if isinstance(expr, list) and expr and expr[0] == 'cat':
        return expr[1:]
    return [expr]


def find_message_differences(m1, m2):
    """
    Compare two CPSA-style messages and return the elements
    that differ between them.
    """
    l1 = flatten_cat(m1)
    l2 = flatten_cat(m2)

    list1 = []
    list2 = []

    # Find additions in m2
    for item in l2:
        if item not in l1:
            list2.append(item)

    # Find removals from m1
    for item in l1:
        if item not in l2:
            list1.append(item)

    return list1, list2

def remove_quoted_terms(lst):
    """
    Recursively remove any string that is wrapped in quotes,
    e.g., "'n1'" or '"n1"'.
    """
    if not isinstance(lst, list):
        # If it's a string wrapped in quotes, remove it
        if isinstance(lst, str) and ((lst.startswith("'") and lst.endswith("'")) or (lst.startswith('"') and lst.endswith('"'))):
            return None
        return lst

    new_list = []
    for el in lst:
        cleaned = remove_quoted_terms(el)
        if cleaned is not None:
            new_list.append(cleaned)
    return new_list

def parse_and_classify(messages):
    in_agreement = []
    not_in_agreement = []
    encrypted = []
    not_encrypted = []

    for msg in messages:
        pairs = extract_role_message_pairs(msg)

        if "not in agreement" in msg or "not authenticated" in msg:
            not_in_agreement.append(pairs)
        else:
            in_agreement.append(pairs)

        if "not encrypted" in msg:
            if not "contains hash" in msg:
                not_encrypted.append(pairs)
            else:
                encrypted.append(pairs) #if message is not encrypted but contains a hash, still consider it encrypted since the hash provides some integrity protection
        else:
            encrypted.append(pairs)

    return in_agreement, not_in_agreement, encrypted, not_encrypted

def extract_role_message_pairs(msg):
    pattern = r"(\w+)\s+\(message\s+(\d+)\)"
    matches = re.findall(pattern, msg)
    return sorted([(r, int(n)) for r, n in matches], key=lambda x: (x[1], x[0]))