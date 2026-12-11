# © 2026 The MITRE Corporation. All Rights Reserved.

import cpsa_assistant.rewards.missing_variables.utils as utils

def test_find_added_elements():
    l1 = ['enc', 'n1', 'n2', ['pubk', 'a']]
    l2 = ['enc', 'n1', 'n2', 'b', ['pubk', 'a']]

    assert utils.find_added_elements(l1, l2) == ['b']

    l1 = ['enc', 'n1', 'n2', ['pubk', 'a']]
    l2 = ['enc', 'n1', 'n2', ['pubk', 'a'], 'b']

    assert utils.find_added_elements(l1, l2) == ['b']

    l1 = ['enc', 'n1', 'n2']
    l2 = ['enc', 'n1', 'n2', ['pubk', 'a']]

    assert utils.find_added_elements(l1, l2) == [['pubk', 'a']]

    l1 = ['enc', 'n1', 'n2', ['pubk', 'a']]
    l2 = ['enc', 'n1', 'n2', ['hash', 'a', 'b'], ['pubk', 'a']]

    assert utils.find_added_elements(l1, l2) == [['hash', 'a', 'b']]

    l1 = ['enc', 'n1', 'n2', ['pubk', 'a']]
    l2 = ['enc', 'n1', 'n2', 'c', ['hash', 'a', 'b'], ['pubk', 'a']]

    assert utils.find_added_elements(l1, l2) == ['c', ['hash', 'a', 'b']]

    l1 = ['enc', 'n1', 'n2', ['pubk', 'a']]
    l2 = ['enc', 'n1', ['cat', 'n2', 'c'], ['hash', 'a', 'b'], ['pubk', 'a']]

    assert utils.find_added_elements(l1, l2) == ['c', ['hash', 'a', 'b']]

    l1 = ['enc', 'n1', 'n2', ['pubk', 'a']]
    l2 = ['cat', 'a', ['enc', 'n1', ['cat', 'n2', 'c'], ['hash', 'a', 'b'], ['pubk', 'a']]]

    assert utils.find_added_elements(l1, l2) == ['a', 'c', ['hash', 'a', 'b']]

    l1 = ['cat', ['enc', ['enc', 'k', 'n2', ['privk', 'as']], ['pubk', 'c']], 'c', ['enc', 'ak', 'c', 'tk', ['ltk', 'as', 't']], ['enc', 'ak', 'n1', 'tk', 't', 'k']]
    l2 = ['cat', ['enc', ['enc', 'tc', 'k', 'n2', ['privk', 'as']], ['pubk', 'c']], 'c', ['enc', 'ak', 'c', 'tk', ['ltk', 'as', 't']], ['enc', 'ak', 'n1', 'tk', 't', 'k']]

    assert utils.find_added_elements(l1, l2) == ['tc']


def test_find_added_elements():

    ls1 = ['enc', 'n1', 'n2', 'b', ['pubk', 'a']]
    ls2 = ['enc', 'n1', 'n2', 'b', ['pubk', 'a'], 'new']
    assert utils.find_added_elements(ls1, ls2) == ['new']

    ls1 = ['enc', 'n1', 'n2', 'b', ['pubk', 'a']]
    ls2 = ['enc', 'n1', 'n2', 'b', ['pubk', 'a', 'extra']]
    assert utils.find_added_elements(ls1, ls2) == ['extra']  

    ls1 = ['enc', 'n1', 'n2', 'b', ['pubk', 'a']]
    ls2 = ['enc', 'n1', 'n2', 'b', ['pubk', 'a']]
    assert utils.find_added_elements(ls1, ls2) == []    

    ls1 = ['enc', 'n1', 'n2', 'b', ['pubk', 'a']]
    ls2 = ['enc', 'n1', 'n2', 'b']
    assert utils.find_added_elements(ls1, ls2) == []

    ls1 = ['enc', 'n1', 'n2', 'b', ['pubk', 'a']]
    ls2 = ['enc', 'n1', 'n2', 'b', 'd', 'x', ['pubk', 'a'], 'new']
    assert utils.find_added_elements(ls1, ls2) == ['d', 'x', 'new']

    ls1 = ['enc', 'n1', 'n2', 'b', ['pubk', 'a']]
    ls2 = ['enc', 'n1', 'n2', ['cat', 'b', 'd', 'x'], ['pubk', 'a'], 'new']
    assert utils.find_added_elements(ls1, ls2) == ['d', 'x', 'new']

    ls1 = ['enc', 'n1', 'n2', 'b', ['pubk', 'a']]
    ls2 = ['enc', 'n1', 'n2', ['cat', 'b', 'd', 'x'], ['pubk', 'a'], 'new']
    assert utils.find_added_elements(ls1, ls2) == ['d', 'x', 'new']

    ls1 = ['enc', 'n1', 'n2', 'b', ['pubk', 'a']]
    ls2 = ['enc', 'n1', 'n2', 'b', ['hash', 'a', 'b'], ['pubk', 'a'], 'new']
    assert utils.find_added_elements(ls1, ls2) == [['hash', 'a', 'b'], 'new']

    ls1 = ['enc', 'n1', 'n2', 'b', 'c',['pubk', 'a']]
    ls2 = ['enc', 'n1', 'n2', 'b', ['hash', 'a', 'b'], 'c', ['pubk', 'a'], 'new']
    assert utils.find_added_elements(ls1, ls2) == [['hash', 'a', 'b'], 'new']

    ls1 = ['cat', ['hash', 'n1'], ['enc', 'n2', ['pubk', 'a']]]
    ls2 = ['cat', ['hash', 'n1'], ['enc', ['cat', 'n2', 'b'], ['pubk', 'a']]]
    assert utils.find_added_elements(ls1, ls2) == ['b']

    ls1 = ['cat', 'payload', ['enc', ['enc', 'n', ['privk', 'a']], ['pubk', 'b']]]
    ls2 = ['cat', 'payload', ['enc', ['cat', ['enc', 'n', ['privk', 'a']], 'b'], ['pubk', 'b']]]
    assert utils.find_added_elements(ls1, ls2) == ['b']

