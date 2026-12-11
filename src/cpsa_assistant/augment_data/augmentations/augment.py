# © 2026 The MITRE Corporation. All Rights Reserved.

# augment.py

## This file contains all functions needed to augment the vars and messages

import itertools
from cpsa_assistant.common.list_functions import set_element_at_index, get_element_at_index, get_sublists_with_vars, get_sublists_with_send_recv

## ---- MAIN AUGMENTATION ---

def main_augment(protocol_list, payload, aug_dict):

    ## --- Add augmentation to vars -------
    ## update protocol_list in place
    """Add the payload variable in place and return message-augmentation combinations.

    Populate aug_dict with the candidate messages used by create_augmentation.
    """
    augment_vars(protocol_list, payload)

    ## ----- Augment the messages -----
    # Augmentaions added to dict, combos of augs returned
    combos = augment_messages(protocol_list, aug_dict, payload)

    return combos

## ---- Augmenting the vars ---

def modify_vars_subtree(vars_subtree, payload):
    """Return a variable declaration with the payload added.

    Append the payload to the first data group, or add a new data group if needed.
    """
    # Get the last elements in the vars subtree (excluding the 'vars' element)
    last_elements = vars_subtree[1:]  # Exclude the 'vars' element
    found_data = False  # Flag to check if we found a sublist ending with 'data'

    # Iterate through each sublist in last_elements
    for i in range(len(last_elements)):
        subarray = last_elements[i]
        if isinstance(subarray, list) and len(subarray) > 0:
            # Check if the last element in the subarray is 'data'
            if subarray[-1] == 'data':
                # Prepend 'payload' to the subarray that ends with 'data'
                last_elements[i] = subarray[:-1] + [payload, 'data']
                found_data = True
                break  # Stop after modifying the first matching subarray

    # If no sublist ended with 'data', add ['payload', 'data']
    if not found_data:
        last_elements.append([payload, 'data'])

    # Reconstruct the vars_subtree without extra brackets around last_elements
    modified_vars_subtree = ['vars'] + last_elements

    return modified_vars_subtree

# add the augmentation mesg to vars
def augment_vars(protocol_list, payload):
    # get the variables for each role
        """Add the payload variable to each role declaration in place."""
        var = get_sublists_with_vars(protocol_list)
        # for each role, add the payload to the vars
        for i in range(0, len(var)):
            # modify the subtree
            vars2 = modify_vars_subtree(var[i][1], payload)
            # make the modification in the actual protocol
            set_element_at_index(protocol_list, var[i][0], vars2)

## ---- Augmenting Messages ----

# for each message return (cat payload MESG)
def augment_outside_cat(message, augmentations_dict, indices, payload):

    # Extract indices for sender and receiver
    """Return a payload-wrapped message and register it for the paired message indices."""
    index1 = tuple(indices[0])
    index2 = tuple(indices[1])
    aug_key = (index1, index2)

    if aug_key not in augmentations_dict:
        augmentations_dict[aug_key] = {
            'augmentations': []  # Initialize with an empty list or any default structure you prefer
        }

    # Ensure 'augmentations' is initialized as a list
    if 'augmentations' not in augmentations_dict[aug_key]:
        augmentations_dict[aug_key]['augmentations'] = []

    # Wrap the message (list) in the specified format
    wrapped_message = ['cat', payload, message]

    # Append the wrapped message to the existing augmentations
    augmentations_dict[aug_key]['augmentations'].append(wrapped_message)

    return wrapped_message


# for each (enc MESG b) return (enc (cat payload MESG) b)
def augment_enc_message(expr, payload, augmentations_dict, indices):
    # Extract indices for sender and receiver
    """Build payload variants of encrypted messages and register them in augmentations_dict."""
    index1 = tuple(indices[0])
    index2 = tuple(indices[1])
    aug_key = (index1, index2)

    # Initialize augmentations if not already present
    if 'augmentations' not in augmentations_dict[aug_key]:
        augmentations_dict[aug_key]['augmentations'] = []

    # Base case: If the expression is not a list, return it as-is.
    if not isinstance(expr, list):
        return expr

    # Check if the expression is an encryption (enc ...)
    if expr[0] == 'enc':
        # Extract the message part (all but the last element) and the key (the last element)
        message = expr[1:-1]
        key = expr[-1]

        # Generate augmentations for the inner message (in case of nested `enc`)
        inner_augmentations = []
        for part in message:
            if isinstance(part, list) and part[0] == 'enc':
                # Recursively process nested `enc` structures
                inner_augmentations.extend(augment_enc_message(part, payload, augmentations_dict, indices))

        # Store the results (initially with no augmentation)
        augmentations = []

        # Create augmentations by inserting the `payload` in appropriate positions
        # Augment the entire message first
        augmentations.append(['enc', ['cat', payload] + message, key])

        # If there are inner augmentations, handle them recursively
        for inner_aug in inner_augmentations:
            # Add the original encryption structure with the inner augmentation
            augmentations.append(['enc', inner_aug, key])
            # Add payload to the inner augmented message
            augmentations.append(['enc', ['cat', payload] + [inner_aug], key])

        # Only append the full augmentations (no partial augmentations) to the dict
        augmentations_dict[aug_key]['augmentations'].extend(augmentations)

        return augmentations

    else:
        # If it's not an `enc` expression, return the expression as-is
        return [augment_enc_message(sub_expr, payload, augmentations_dict, indices) for sub_expr in expr]

def augment_messages(protocol_list, aug_dict, payload):

    # get the mesg pairs to augment with their indices
    """Populate aug_dict for matching messages and return their augmentation combinations."""
    message_pairs_index = augmentation_pairings(protocol_list)

    # for each index pair
    # (one message per index pair)
    for index in message_pairs_index:
        # get the actual message as a list
        message_list = get_element_at_index(protocol_list, index[0])

        # perform the first augmentation
        # (cat payload MESG)
        # stored in augmentation dict
        augment_outside_cat(message_list[1], aug_dict, index, payload)

        # find all augmentations based on enc
        #(enc (cat payload MESG) b)
        augment_enc_message(message_list[1], payload, aug_dict, index)

    combos = augmentation_combinations(aug_dict)

    return combos

def create_augmentation(combo, aug_dict, protocol_list):
    """Apply one registered augmentation combination to protocol_list in place."""
    for (key, dict_index) in combo:
        # Extract indices for sender and receiver
        index1 = list(key[0])
        index2 = list(key[1])

        aug_message = aug_dict[key]['augmentations'][dict_index]

        # going to access the message after the send or recv
        (index1).append(1)
        (index2).append(1)

        # change the message to the augmented form for index1
        set_element_at_index(protocol_list, index1, aug_message)
        # change the message to the augmented form for index2
        set_element_at_index(protocol_list, index2, aug_message)

## ---- Augmentation Pairing and Combos ----

def pair_by_position_with_indices(arrays):
    """Return index pairs whose message contents match.

    Compare the message terms without their enclosing send or recv operators.
    """

    pairings = []

    # Iterate through all message pairs
    for i in range(len(arrays)):
        for j in range(i + 1, len(arrays)):  # Compare each message with the others
            # Extract the messages for comparison
            message1 = arrays[i][1]
            message2 = arrays[j][1]

            # Check if the messages match excluding 'send' or 'recv'
            if message1[1] == message2[1]:  # Compare the main content
                # If they match, store the indices
                pairings.append((arrays[i][0], arrays[j][0]))  # Store the indices as tuples

    return pairings

# finds all message pairings
def augmentation_pairings(protocol_list):
    # get the messages to augment
    """Return matching message-index pairs from the protocol traces."""
    messages = get_sublists_with_send_recv(protocol_list)

    # find which messages are pairs
    # these need to be augmented together
    message_pairs_index = pair_by_position_with_indices(messages)

    return message_pairs_index

# find all possible combinations of all the augmentations
def augmentation_combinations(augmentations_dict):
    # Extract the augmentations and their keys
    """Return nonempty combinations of registered message augmentations."""
    keys = list(augmentations_dict.keys())
    augmentation_lists = [list(enumerate(augmentations_dict[key]['augmentations'])) for key in keys]

    # Generate all possible combinations where at least one augmentation is selected from one or more keys
    all_combinations = []

    # Iterate over combinations of different lengths (1 key, 2 keys, ..., all keys)
    for r in range(1, len(keys) + 1):
        # Create combinations of keys of length r
        for key_combo in itertools.combinations(range(len(keys)), r):
            # For each combination of keys, generate product of augmentations (one per key)
            selected_augmentations = [augmentation_lists[i] for i in key_combo]
            for augmentation_combo in itertools.product(*selected_augmentations):
                # Create a list of (key, index) pairs
                combination_info = [(keys[i], index) for i, (index, augmentation) in zip(key_combo, augmentation_combo)]
                all_combinations.append(combination_info)

    return all_combinations
