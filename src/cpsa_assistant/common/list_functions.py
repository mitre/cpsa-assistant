# © 2026 The MITRE Corporation. All Rights Reserved.

#list_functions.py

#including cpsa <--> list functions

def remove_semicolon_comments(text: str) -> str:
    """
    Removes each substring starting from a semicolon ';' to the end of the line.
    """
    result_lines = []
    for line in text.splitlines():
        if ';' in line:
            # Keep content before the first semicolon, plus any newline at the end
            semicolon_index = line.index(';')
            # Keep only what is before the first semicolon, then re-attach newline
            cleaned_line = line[:semicolon_index]
            result_lines.append(cleaned_line)
        else:
            result_lines.append(line)
    return ''.join(result_lines)

# change the cpsa into a list - MODIFY FOR "QUOT"
def cpsa_to_lst(expression):

    # Pre-clean the expression
    expression = remove_semicolon_comments(expression)
    expression = expression.replace('\n', ' ').replace('\t', ' ').replace('\\n', ' ').replace('\\t', ' ')
    expression = ' '.join(expression.split())  # remove extra spaces

    stack = []
    result = []
    current = ""
    for char in expression:
        if char == '(':
            if current.strip():
                result.append(current.strip())
            current = ""
            stack.append(result)
            result = []
        elif char == ')':
            if current.strip():
                result.append(current.strip())
            current = ""
            sub_result = result[:]
            if len(stack) == 1:
                stack[0].extend(sub_result)
                result = stack.pop()
            else:
                result = stack.pop()
                result.append(sub_result)
        elif char == ' ':
            if current.strip():
                result.append(current.strip())
            current = ""
        else:
            current += char
    if current.strip():
        result.append(current.strip())
    return result

def lst_to_cpsa(nested_list):
    """
    Recursively converts a nested list representation of a protocol into a formatted string.

    Args:
        nested_list (list): The nested list to convert.

    Returns:
        str: The formatted string representation of the protocol.
    """
    result = []

    for item in nested_list:
        if isinstance(item, list):
            # Recursive case for nested lists
            result.append('(' + lst_to_cpsa(item) + ')')
        elif isinstance(item, str):
            # Handle string items
            result.append(item)

    return ' '.join(result)


def set_element_at_index(lst, indices, new_value):
    """
    Sets the element at the given index in a nested list structure to the new value.
    
    Args:
        lst: The nested list to modify.
        indices: A list of indices representing the path to the element.
        new_value: The value to set at the specified index.
    
    Returns:
        The modified list with the updated value.
    """
    element = lst
    for i in indices[:-1]:
        element = element[i]  # Traverse the nested list
    element[indices[-1]] = new_value  # Set the new value at the final index

    return lst

def get_element_at_index(tree, index_path):
    """
    Retrieves the element in a nested list (tree) at the specified index path.

    Args:
        tree: The nested list representing the tree structure.
        index_path: A list of indices representing the path to the desired element.

    Returns:
        The element at the specified index path.
    """
    element = tree
    for idx in index_path:
        if isinstance(element, list) and idx < len(element):
            element = element[idx]
        else:
            raise IndexError(f"Index {idx} out of bounds for the current element.")
    return element

# finds the indices for a specific element in a nested_list

# remove an element based on index

# remove an entire sublist

# remove a specific sublist


def combine_with_parentheses(lst):
    # Join all elements of the list with spaces in-between
    concatenated = ' '.join(map(str, lst))
    # Add parentheses at the ends
    result = f"({concatenated})"
    return result


def get_sublists_with_node(nested_list, node_filter):
    """
    Extracts sublists from the given nested list based on a filtering function and tracks their indices.

    Args:
        nested_list: A nested list representing the structure.
        node_filter: A callable that takes a node and returns True if it should be included.

    Returns:
        A list of tuples, where each tuple contains the index path and the matching subtree.
    """
    def traverse(node, index_path):
        """Recursively traverses the nested list and extracts subtrees that match the filter."""
        if isinstance(node, list):
            if node_filter(node):  # Check if the node matches the filter
                matching_sublists.append((index_path.copy(), node))
            for index, child in enumerate(node):  # Traverse children
                traverse(child, index_path + [index])

    matching_sublists = []
    traverse(nested_list, [])
    return matching_sublists

#Extracts lists that start with 'vars' from the given nested list and tracks their indices.
def get_sublists_with_vars(nested_list):

    return get_sublists_with_node(nested_list, lambda node: node and node[0] == 'vars')

# Extracts subtrees that start with 'send' or 'recv' from the given nested list and tracks their indices.
def get_sublists_with_send_recv(nested_list):

    return get_sublists_with_node(nested_list, lambda node: node and node[0] in {'send', 'recv'})

#Extracts lists that start with 'defrole' from the given nested list and tracks their indices.

#Extracts lists that start with 'defrole' from the given nested list and tracks their indices.


def find_role(main_list, element):
    # do not allow empty string as a role
    if not element:
        return None

    for i, sublist in enumerate(main_list):
        if element in sublist:
            return (i, sublist.index(element))  # Return the index of the element in the sublist
    return None  # Return None if the element is not found

def find_mesg(role_index, mesg_num):
    """Return a message's list position, requiring a nonnegative integer index."""
    if type(mesg_num) is not int or mesg_num < 0:
        raise ValueError("Message index must be a nonnegative integer")

    # cpsa format (defrole (vars ...) (trace[0] (send msg)[1] ...))
    # msg index starts at 0, adding one since trace
    # final 1 at end to avoid send or recv
    message_index = (role_index, 3, (mesg_num + 1), 1)
    return message_index


def get_message_at_location(protocol, location):
    protocol = cpsa_to_lst(protocol)

    role, msg_num = location

    role_idx = find_role(protocol, role)
    msg_idx = find_mesg(role_idx[0], msg_num)

    return get_element_at_index(protocol, msg_idx)

#recursively replaces all occurances of a value in a nested list with a new value based on the mapping
def replace_in_nested(data, mapping):
    if isinstance(data, list):
        return [replace_in_nested(item, mapping) for item in data]
    else:
        return mapping.get(data, data)
