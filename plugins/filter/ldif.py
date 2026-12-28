# -*- coding: utf-8 -*-
# Copyright: (c) 2019, Valdemar Lemche (@atterdag)
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)
"""Filters that read and write LDIF (RFC 2849). They never put a value in an error message."""
from __future__ import absolute_import, division, print_function
__metaclass__ = type

import base64
import binascii
import re
from collections.abc import Mapping, Sequence

from ansible.errors import AnsibleFilterError

LINE_LENGTH = 76
ATTRIBUTE = re.compile(r'(?:[A-Za-z][A-Za-z0-9-]*|[0-9]+(?:\.[0-9]+)*)(?:;[A-Za-z0-9-]+)*')
# What RFC 2849 allows without base64. A space at the end is legal, but editors remove it.
SAFE = re.compile(r'(?:[\x01-\x09\x0b\x0c\x0e-\x1f!-9;=-\x7f](?:[\x01-\x09\x0b\x0c\x0e-\x7f]*[\x01-\x09\x0b\x0c\x0e-\x1f!-\x7f])?)?')
# These lines have a meaning of their own in LDIF, so they cannot be attributes.
RESERVED = ('dn', 'changetype', 'control')


def is_list(value):
    return isinstance(value, Sequence) and not isinstance(value, (str, bytes))


def to_bytes(value, where):
    """Turn one value into the bytes that the directory stores."""
    if isinstance(value, bool):
        return b'TRUE' if value else b'FALSE'
    if isinstance(value, int):
        return str(value).encode()
    if isinstance(value, str):
        try:
            return value.encode('utf-8')
        except UnicodeEncodeError:
            raise AnsibleFilterError('to_ldif: %s has a value that is not valid Unicode.' % where) from None
    if isinstance(value, bytes):
        return value
    if isinstance(value, Mapping) and list(value) == ['base64']:
        try:
            return base64.b64decode(value['base64'], validate=True)
        except (binascii.Error, TypeError, ValueError):
            raise AnsibleFilterError('to_ldif: %s has a value that is not valid base64.' % where) from None
    raise AnsibleFilterError(
        'to_ldif: %s has a value of type %s. Use a string, an integer, a boolean, or a dictionary with only the key base64.'
        % (where, type(value).__name__))


def to_lines(name, value):
    """Write one value, on more than one line if it is long."""
    try:
        text = value.decode('ascii')
    except UnicodeDecodeError:
        text = None
    if text is not None and SAFE.fullmatch(text):
        line = '%s: %s' % (name, text) if text else name + ':'
    else:
        line = '%s:: %s' % (name, base64.b64encode(value).decode('ascii'))
    lines = [line[:LINE_LENGTH]]
    for start in range(LINE_LENGTH, len(line), LINE_LENGTH - 1):
        lines.append(' ' + line[start:start + LINE_LENGTH - 1])
    return lines


def to_ldif(data):
    """Turn a list of entries into LDIF."""
    if not is_list(data):
        raise AnsibleFilterError('to_ldif: needs a list of entries, not %s.' % type(data).__name__)
    entries = []
    for number, entry in enumerate(data, 1):
        if not (is_list(entry) and len(entry) == 2 and isinstance(entry[0], str) and isinstance(entry[1], Mapping)):
            raise AnsibleFilterError('to_ldif: entry %d is not a list of a DN and a dictionary of attributes.' % number)
        dn = to_lines('dn', to_bytes(entry[0], 'the DN of entry %d' % number))
        lines = []
        for name, values in entry[1].items():
            if not (isinstance(name, str) and ATTRIBUTE.fullmatch(name)) or name.lower() in RESERVED:
                raise AnsibleFilterError('to_ldif: entry %d has an attribute with a name that LDIF does not allow.' % number)
            for value in values if is_list(values) else [values]:
                lines.extend(to_lines(name, to_bytes(value, 'attribute %s of entry %d' % (name, number))))
        if not lines:
            raise AnsibleFilterError('to_ldif: entry %d has no attributes with a value.' % number)
        entries.append('\n'.join(dn + lines) + '\n')
    return '\n'.join(entries)


def logical_lines(text):
    """Yield (line number, line) with long lines joined and comments removed. An empty line ends an entry."""
    number, current = 0, None
    for position, line in enumerate(re.split(r'\r?\n', text), 1):
        if line.startswith(' '):
            if current is None:
                raise AnsibleFilterError('from_ldif: line %d continues a line that is not there.' % position)
            current += line[1:]
            continue
        if current is not None and not current.startswith('#'):
            yield number, current
        if line:
            number, current = position, line
        else:
            yield position, ''
            current = None
    if current is not None and not current.startswith('#'):
        yield number, current


def parse_line(number, line):
    """Split a line into the name and the bytes of the value."""
    name, colon, rest = line.partition(':')
    if not colon or not ATTRIBUTE.fullmatch(name):
        raise AnsibleFilterError('from_ldif: line %d is not "attribute: value".' % number)
    if rest.startswith('<'):
        raise AnsibleFilterError('from_ldif: line %d points to a file or URL, which this filter does not read.' % number)
    if not rest.startswith(':'):
        return name, rest.lstrip(' ').encode('utf-8', 'surrogatepass')
    try:
        return name, base64.b64decode(rest[1:].strip(' '), validate=True)
    except (binascii.Error, ValueError):
        raise AnsibleFilterError('from_ldif: line %d is not valid base64.' % number) from None


def from_bytes(value):
    """Return text as a string, and anything else in a form that JSON and to_ldif can take."""
    try:
        return value.decode('utf-8')
    except UnicodeDecodeError:
        return {'base64': base64.b64encode(value).decode('ascii')}


def from_ldif(data):
    """Turn LDIF into a list of entries."""
    if isinstance(data, bytes):
        try:
            data = data.decode('utf-8')
        except UnicodeDecodeError:
            raise AnsibleFilterError('from_ldif: the text is not UTF-8.') from None
    if not isinstance(data, str):
        raise AnsibleFilterError('from_ldif: needs text, not %s.' % type(data).__name__)
    entries, entry, first = [], None, True
    for number, line in logical_lines(data):
        if not line:
            entry = None
            continue
        name, value = parse_line(number, line)
        if first and name.lower() == 'version':
            if value != b'1':
                raise AnsibleFilterError('from_ldif: line %d has a version of LDIF other than 1.' % number)
            first = False
            continue
        first = False
        if name.lower() in ('changetype', 'control'):
            raise AnsibleFilterError('from_ldif: line %d describes a change. This filter reads only entries.' % number)
        if name.lower() == 'dn':
            if entry is not None:
                raise AnsibleFilterError('from_ldif: line %d has a second DN. An empty line must separate entries.' % number)
            dn = from_bytes(value)
            if not isinstance(dn, str):
                raise AnsibleFilterError('from_ldif: line %d has a DN that is not UTF-8.' % number)
            entry = {}
            entries.append([dn, entry])
        elif entry is None:
            raise AnsibleFilterError('from_ldif: line %d belongs to an entry without a DN.' % number)
        else:
            entry.setdefault(name, []).append(from_bytes(value))
    return entries


class FilterModule(object):
    def filters(self):
        return {'from_ldif': from_ldif, 'to_ldif': to_ldif}
