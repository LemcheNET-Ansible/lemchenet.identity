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
    version: v0.1.1  # a release tag
```

```bash
ansible-galaxy collection install -r requirements.yml
```

## Content

| Role | What it does |
| :-- | :-- |
| `directory_server_install` | Installs 389 Directory Server, an LDAP server, and creates an instance that clients log in to over TLS |
| `directory_server_replication_configure` | Replicates a suffix between two or more servers |
| `directory_server_uninstall` | Removes an instance **with its data**, and the packages when no other instance is left |
| `openssl_root_ca_install` | Creates a root certificate authority: a key, a certificate and a revocation list. It never replaces an existing key or certificate |

`ansible-doc -t role lemchenet.identity.openssl_root_ca_install` describes the variables, and the same for the other roles.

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

```yaml
- name: Create two directory servers that replicate to each other
  hosts: ldap1.example.com,ldap2.example.com
  vars:
    directory_server_install_suffix: dc=example,dc=com
    directory_server_install_root_password: "{{ my_secret_root_password }}"
    directory_server_install_tls_certificate: /etc/ssl/certs/ldap.crt
    directory_server_install_tls_private_key: /etc/ssl/private/ldap.key
    directory_server_install_ca_certificates:
      - name: Example Root CA
        path: /etc/ssl/root-ca/ca.crt
    directory_server_replication_configure_suffix: dc=example,dc=com
    directory_server_replication_configure_password: "{{ my_secret_replication_password }}"
    directory_server_replication_configure_replica_id: "{{ 1 if inventory_hostname == 'ldap1.example.com' else 2 }}"
    directory_server_replication_configure_partners:
      - host: "{{ 'ldap2' if inventory_hostname == 'ldap1.example.com' else 'ldap1' }}.example.com"
  tasks:
    - name: Install the servers
      ansible.builtin.include_role:
        name: lemchenet.identity.directory_server_install

    - name: Replicate
      ansible.builtin.include_role:
        name: lemchenet.identity.directory_server_replication_configure
```

New servers have different data, so the last step fails until you choose which data to keep. This **deletes the data
of the other servers**, so do it once and do not keep it in the inventory:

```bash
ansible-playbook directory.yml --extra-vars directory_server_replication_configure_initialize_from=ldap1.example.com
```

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

Version 0.1.1 has everything in the tables above.

Every role works with `--check`, also on a new host. Two things it cannot show: what follows the
installation of a server that is not there yet, and whether the agreements between servers are right.

Tested on 29 December 2026: `make test` with ansible-core 2.22.1 and the oldest supported version,
2.20, and `make integration`, which loads the output of `to_ldif` into OpenLDAP in an Ubuntu 24.04
container, exports it again, and compares it with `from_ldif`. For `openssl_root_ca_install` it lets
OpenSSL check the CA and a revoked certificate, and checks that a wrong password, a missing key or
another name leave the files as they are. For the directory server it uses an LDAP client, renews a
certificate, replicates between two instances in both directions, and builds a lost server again from
its partner. By hand, every role also ran in check mode, on a new host and on a finished one. No real CA or directory has used the roles yet, and the two instances shared one host.

Not supported: LDIF that describes changes (`changetype`), and values that point to a file or URL.

## Licence

GPL-3.0-or-later. See [LICENSE](LICENSE).
