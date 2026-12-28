# -*- coding: utf-8 -*-
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)
from __future__ import absolute_import, division, print_function
__metaclass__ = type

import base64

import pytest

from ansible.errors import AnsibleFilterError
from ansible_collections.lemchenet.identity.plugins.filter.ldif import from_ldif, to_ldif

DN = 'dc=example,dc=com'


def entry(**attributes):
    return [[DN, attributes]]


def test_text():
    assert to_ldif([
        [DN, {'objectClass': ['dcObject', 'organization'], 'dc': 'example', 'o': ['Example']}],
        ['ou=people,' + DN, {'ou': ['people']}],
    ]) == '''dn: dc=example,dc=com
objectClass: dcObject
objectClass: organization
dc: example
o: Example

dn: ou=people,dc=example,dc=com
ou: people
'''


@pytest.mark.parametrize('value, line', [
    ('plain', 'a: plain'),
    ('', 'a:'),
    ('a: b', 'a: a: b'),
    (' space first', 'a:: ' + base64.b64encode(b' space first').decode()),
    ('space last ', 'a:: ' + base64.b64encode(b'space last ').decode()),
    (':colon', 'a:: OmNvbG9u'),
    ('<url', 'a:: PHVybA=='),
    ('two\nlines', 'a:: dHdvCmxpbmVz'),
    ('two\n', 'a:: dHdvCg=='),
    ('\0', 'a:: AA=='),
    ('Søren', 'a:: U8O4cmVu'),
    (1000, 'a: 1000'),
    (True, 'a: TRUE'),
    (False, 'a: FALSE'),
    ({'base64': '/9j/'}, 'a:: /9j/'),
])
def test_values(value, line):
    assert to_ldif(entry(a=[value])) == 'dn: %s\n%s\n' % (DN, line)


@pytest.mark.parametrize('value', [
    'plain', '', ' ', ' first', 'last ', ':', '<', '# no comment', 'a\nb', 'a\r\nb', '\n', 'Søren', '日本', 'x' * 500, 'ø' * 500,
    'tab\t', '\x7f', '- ', {'base64': '/9j/4AAQ'},
])
@pytest.mark.parametrize('newline', ['\n', '\r\n'])
def test_round_trip(value, newline):
    data = [['cn=Søren,' + DN, {'cn': ['Søren', value], 'a;lang-da': [value]}], [DN, {'1.2.3': [value]}]]
    ldif = to_ldif(data)
    assert from_ldif(ldif.replace('\n', newline)) == data
    assert max(len(line) for line in ldif.split('\n')) <= 76


def test_every_length_around_the_fold():
    for length in range(60, 240):
        assert from_ldif(to_ldif(entry(a=['x' * length]))) == entry(a=['x' * length])


def test_example_of_the_rfc():
    assert from_ldif('''version: 1
# a comment
 that goes on
dn: cn=Barbara Jensen, ou=Product Development, dc=airius, dc=com
objectclass: top
objectclass: person
description:Babs is a big sailing fan, and travels extensively in sea
 rch of perfect sailing conditions.
title:: UHJvZHVjdCBNYW5hZ2Vy


dn:: b3U95Za25qWt6YOoLG89QWlyaXVz
ou;lang-ja:: 5Za25qWt6YOo
''') == [
        ['cn=Barbara Jensen, ou=Product Development, dc=airius, dc=com', {
            'objectclass': ['top', 'person'],
            'description': ['Babs is a big sailing fan, and travels extensively in search of perfect sailing conditions.'],
            'title': ['Product Manager'],
        }],
        ['ou=営業部,o=Airius', {'ou;lang-ja': ['営業部']}],
    ]


@pytest.mark.parametrize('text', ['', '\n\n', 'version: 1\n', '# only a comment'])
def test_nothing(text):
    assert from_ldif(text) == []


def test_empty_list():
    assert to_ldif([]) == ''


def test_attribute_without_values_is_left_out():
    assert to_ldif(entry(a=[], b='1')) == 'dn: %s\nb: 1\n' % DN


SECRET = 'hunter2'


@pytest.mark.parametrize('data, message', [
    (SECRET, 'needs a list'),
    ({'dn': SECRET}, 'needs a list'),
    ([SECRET], 'entry 1 is not'),
    ([[DN, [SECRET]]], 'entry 1 is not'),
    ([[DN, {'a': 'b'}, SECRET]], 'entry 1 is not'),
    (entry(), 'entry 1 has no attributes'),
    (entry(a=[]), 'entry 1 has no attributes'),
    ([[DN, {'a': 'b'}], [DN, {'a\nuserPassword': SECRET}]], 'entry 2 has an attribute with a name'),
    ([[DN, {'a\n': SECRET}]], 'attribute with a name'),
    (entry(changetype='delete'), 'attribute with a name'),
    (entry(DN=SECRET), 'attribute with a name'),
    (entry(a=[None]), 'attribute a of entry 1 has a value of type NoneType'),
    (entry(a=[1.5]), 'type float'),
    (entry(a=[[SECRET]]), 'type list'),
    (entry(a={'password': SECRET}), 'type dict'),
    (entry(a={'base64': SECRET + '!'}), 'not valid base64'),
    (entry(a={'base64': None}), 'not valid base64'),
])
def test_to_ldif_errors(data, message):
    with pytest.raises(AnsibleFilterError) as error:
        to_ldif(data)
    assert message in str(error.value)
    assert SECRET not in str(error.value)


@pytest.mark.parametrize('text, message', [
    ([SECRET], 'needs text'),
    (' %s\n' % SECRET, 'line 1 continues'),
    ('dn: a=b\n\n %s\n' % SECRET, 'line 3 continues'),
    ('dn: a=b\n%s\n' % SECRET, 'line 2 is not'),
    ('dn: a=b\na b: %s\n' % SECRET, 'line 2 is not'),
    ('dn: a=b\nuserPassword:: %s!\n' % SECRET, 'line 2 is not valid base64'),
    ('dn: a=b\na:< file:///%s\n' % SECRET, 'line 2 points to a file'),
    ('dn: a=b\nchangetype: add\na: %s\n' % SECRET, 'line 2 describes a change'),
    ('dn: a=b\ndn: %s\n' % SECRET, 'line 2 has a second DN'),
    ('a: %s\n' % SECRET, 'line 1 belongs to an entry without a DN'),
    ('dn:: /9j/\n', 'line 1 has a DN that is not UTF-8'),
    ('version: 2\n', 'line 1 has a version'),
    (b'dn: \xff\n', 'not UTF-8'),
])
def test_from_ldif_errors(text, message):
    with pytest.raises(AnsibleFilterError) as error:
        from_ldif(text)
    assert message in str(error.value)
    assert SECRET not in str(error.value)
