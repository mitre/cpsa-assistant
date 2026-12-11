# © 2026 The MITRE Corporation. All Rights Reserved.

#common/file_functions.py

import json

from .list_functions import lst_to_cpsa

def load_from_file(filepath):
    with open(filepath, 'r') as file:
        return file.read().strip()

def load_from_json(filename):
    with open(filename, 'r') as file:
        return json.load(file)

def write_to_file(file_path, content):
    """Write content, overwriting the file and propagating failures to the caller."""
    with open(file_path, 'w') as file:
        file.write(content)

def write_to_json(filename, content):
    with open(filename, "w") as file:
        json.dump(content, file, indent=4)

def append_to_file(filepath, content):
    """Append content and a newline, propagating failures to the caller."""
    with open(filepath, 'a') as file:
        file.write(content)
        file.write('\n')


def write_protocol_with_suggestion_and_defgoal_to_file(protocol_list_copy, defgoal, output_file_path):

    cpsa = lst_to_cpsa(protocol_list_copy)
    cpsa = '(' + cpsa + ')'
    cpsa = replace_newline(cpsa)
    cpsa = remove_escape_quotes(cpsa)
    write_to_file(output_file_path, cpsa)

    # get the new defgoal
    if type(defgoal) == list:
        defgoal = lst_to_cpsa(defgoal)
        defgoal = '(' + defgoal + ')'
        defgoal = replace_newline(defgoal)
        defgoal = remove_escape_quotes(defgoal)
    append_to_file(output_file_path, "\n\n")
    append_to_file(output_file_path, defgoal)

def convert_protocol_and_goal_lst(protocol, defgoal):

    if type(protocol) == list:
        cpsa = lst_to_cpsa(protocol)
        cpsa = '(' + cpsa + ')'
        cpsa = replace_newline(cpsa)
        cpsa = remove_escape_quotes(cpsa)

    # get the new defgoal
    if type(defgoal) == list:
        defgoal = lst_to_cpsa(defgoal)
        defgoal = '(' + defgoal + ')'
        defgoal = replace_newline(defgoal)
        defgoal = remove_escape_quotes(defgoal)

    return cpsa, defgoal

def write_protocol_and_defgoal_to_file(protocol:str, defgoal:str, output_file_path:str):

    write_to_file(output_file_path, protocol)

    append_to_file(output_file_path, "\n\n")

    append_to_file(output_file_path, defgoal)

def remove_escape_quotes(input_str):
    return input_str.replace('\\"', '"')

def replace_newline(protocol_str):
    return protocol_str.replace('\\n', '\n')
