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

| Role | What it does |
| :-- | :-- |
| `openssl_root_ca_install` | Creates a root certificate authority: a key, a certificate and a revocation list. It never replaces an existing key or certificate |

`ansible-doc -t role lemchenet.identity.openssl_root_ca_install` describes the variables.

```yaml
- name: Create a root CA
  hosts: ca
  tasks:
    - name: Create the root CA
      ansible.builtin.include_role:
        name: lemchenet.identity.openssl_root_ca_install
      vars:
        openssl_root_ca_install_common_name: Example Root CA
        openssl_root_ca_install_password: "{{ my_secret_ca_password }}"
```

Back up the folder `/etc/ssl/root-ca` and the password. Without them the CA is lost.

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
container, exports it again, and compares it with `from_ldif`. For `openssl_root_ca_install` it lets
OpenSSL check the CA and a revoked certificate, and checks that a wrong password, a missing key or
another name leave the files as they are. No real CA has used the role yet.

Not supported: LDIF that describes changes (`changetype`), and values that point to a file or URL.

## Licence

GPL-3.0-or-later. See [LICENSE](LICENSE).
