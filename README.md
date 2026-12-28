<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/LemcheNET-Ansible/.github/main/branding-kit/logos/svg/logo-horizontal-dark.svg">
    <img src="https://raw.githubusercontent.com/LemcheNET-Ansible/.github/main/branding-kit/logos/svg/logo-horizontal-light.svg" alt="Lemche.NET Ansible" height="84">
  </picture>
</p>

# lemchenet.identity

Roles and filters for directories, domains and certificate authorities

## Install

```yaml
# requirements.yml
collections:
  - name: git+https://github.com/LemcheNET-Ansible/lemchenet.identity.git
    type: git
    version: v0.0.0  # a release tag
```

```bash
ansible-galaxy collection install -r requirements.yml
```

## Content

| Filter | What it does |
| :-- | :-- |
| `to_ldif` | Turns a list of directory entries into LDIF, the text format of LDAP directories |
| `from_ldif` | Turns LDIF into a list of directory entries |

`ansible-doc -t filter lemchenet.identity.to_ldif` describes the data. The filters need no Python library.

```yaml
- name: Write an LDIF file
  ansible.builtin.copy:
    content: "{{ entries | lemchenet.identity.to_ldif }}"
    dest: /root/people.ldif
    mode: "0600"
  vars:
    entries:
      - - cn=Jane Doe,ou=people,dc=example,dc=com
        - objectClass: [inetOrgPerson]
          cn: [Jane Doe]
          sn: [Doe]
```

Entries can hold passwords: use `no_log: true` on tasks that show them. The error messages of the filters
never contain a value.

## Status

Nothing is released yet.

Tested on 28 December 2026: `make test` with ansible-core 2.22.1 and the oldest supported version,
2.20, and `make integration`, which loads the output of `to_ldif` into OpenLDAP in an Ubuntu 24.04
container, exports it again, and compares it with `from_ldif`.

Not supported: LDIF that describes changes (`changetype`), and values that point to a file or URL.

## Licence

GPL-3.0-or-later. See [LICENSE](LICENSE).
