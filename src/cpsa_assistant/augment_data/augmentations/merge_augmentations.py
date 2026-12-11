# © 2026 The MITRE Corporation. All Rights Reserved.

# Merge augmentations
def merge_augmentations(a, b):
    # Atomic
    """Return a merged message term combining the suggested repair and augmentation."""
    if not isinstance(a, list) or not isinstance(b, list):
        return a if a == b else a

    # WRAPPER DOMINATES
    if a and a[0] == 'cat':
        return _merge_into_container(a, b)
    if b and b[0] == 'cat':
        return _merge_into_container(b, a)

    # PEER MERGE (same constructor at this level)
    if mergeable(a, b):
        merged_middle = _merge_middle(a[1:-1], b[1:-1])
        # Always use a[-1] as the last element (it’s already merged inside _merge_middle)
        return [a[0]] + merged_middle + [a[-1]]

    # Recurse sublists
    merged = []
    for i in range(max(len(a), len(b))):
        elem_a = a[i] if i < len(a) else None
        elem_b = b[i] if i < len(b) else None
        if elem_a is not None and elem_b is not None:
            if isinstance(elem_a, list) and isinstance(elem_b, list):
                merged.append(merge_augmentations(elem_a, elem_b))
            elif elem_a == elem_b:
                merged.append(elem_a)
            else:
                merged.append(elem_a)
        elif elem_a is not None:
            merged.append(elem_a)
        else:
            merged.append(elem_b)
    return merged


def _merge_into_container(container, target):
    """Return a container with compatible nested terms merged with the target."""
    merged = []
    for e in container:
        if isinstance(e, list) and contains_mergeable(e, target):
            merged.append(merge_augmentations(e, target))
        else:
            merged.append(e)
    # Do NOT blindly append target — all contents merged recursively
    return merged

def mergeable(a, b):
    """Return whether two list terms share a constructor and final element."""
    return (
        isinstance(a, list)
        and isinstance(b, list)
        and len(a) >= 3
        and len(b) >= 3
        and a[0] == b[0]
        and a[-1] == b[-1]
    )


def contains_mergeable(container, target):
    """Return whether a container or any nested term can merge with the target."""
    if mergeable(container, target):
        return True
    if isinstance(container, list):
        return any(contains_mergeable(e, target) for e in container)
    return False


def _merge_middle(m1, m2):
    """Return the combined middle terms of two compatible message expressions."""
    merged = list(m1)
    for elem in m2:
        merged = _merge_middle_add(merged, elem)
    return merged


def _merge_middle_add(merged, elem):
    # CAT dominance
    """Merge one term into the middle-term list and return the resulting list."""
    if isinstance(elem, list) and elem and elem[0] == 'cat':
        new_merged = []

        for existing in merged:
            # If existing is a list, try to merge cat inside it
            if isinstance(existing, list):
                new_merged.append(merge_augmentations(existing, elem))
            else:
                # Remove primitive if cat contains it
                if existing not in elem[1:]:
                    new_merged.append(existing)

        # Only append cat if it wasn't merged into something
        if not any(
            isinstance(x, list) and x[0] == 'cat'
            for x in new_merged
        ):
            new_merged.append(elem)

        return new_merged

    # Same-constructor recursive merge
    if isinstance(elem, list):
        for i, existing in enumerate(merged):
            if isinstance(existing, list) and existing[0] == elem[0]:
                merged[i] = merge_augmentations(existing, elem)
                return merged
        merged.append(elem)
        return merged

    # Primitive
    if elem not in merged:
        merged.append(elem)

    return merged