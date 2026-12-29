================================
lemchenet.identity Release Notes
================================

.. contents:: Topics

v0.2.0
======

Major Changes
-------------

- directory_server_backup_configure role - export the entries of an instance every night with a systemd timer. This role is new.

v0.1.1
======

Bugfixes
--------

- directory_server_install role - start a stopped instance before reading its settings. The role failed there.
- directory_server_install, directory_server_replication_configure, directory_server_uninstall roles - report in check mode what would change. The tasks were skipped, so it looked as if nothing would.
- directory_server_replication_configure role - fail with a clear message when the instance does not run.
- directory_server_replication_configure role - work in check mode before the instance exists, and with ``check_mode`` on the role.
- openssl_root_ca_install role - work in check mode on a new host, and when the certificate is gone.

v0.1.0
======

Major Changes
-------------

- directory_server_install role - install 389 Directory Server and create an instance. It comes from ansible-role-idm_install v1.0.0.
- directory_server_replication_configure role - replicate a suffix between servers. It comes from ansible-role-idm_replication v1.0.0.
- directory_server_uninstall role - remove an instance, and the packages when it was the last one. It comes from ansible-role-idm_uninstall v1.0.0.
- openssl_root_ca_install role - create a root CA with a key, a certificate and a revocation list. It comes from ansible-role-openssl_root_ca_install v1.0.0. The YubiKey steps, ``openssl.cnf`` and the folders for signing with ``openssl ca`` are left out.
- to_ldif, from_ldif filters - write and read LDIF. They come from ansible-filters-ldif 0.0.11, and are written anew without the library ``python-ldap``.

Minor Changes
-------------

- directory_server_install role - no longer install Cockpit.
- directory_server_install role - take the certificates, ports and settings as variables, and passwords too.
- directory_server_install role - work without a certificate, with one that the server signs itself.
- directory_server_uninstall role - no longer run ``autoremove``, which can remove packages of others.
- openssl_root_ca_install role - keep the files in one folder, ``/etc/ssl/root-ca`` by default.
- openssl_root_ca_install role - make keys of 4096 bits, and store them as PKCS#8. The old role made 2048 bits.
- openssl_root_ca_install role - no longer set the private key as a fact.
- openssl_root_ca_install role - take the password from ``openssl_root_ca_install_password``.
- to_ldif filter - keep the order of the attributes. The old filter sorted them.
- to_ldif filter - take single values, integers and booleans, and not only lists of strings.

Bugfixes
--------

- directory_server_install role - delete the file with the root password. The old role left it on the server.
- directory_server_install role - import a renewed server or CA certificate. The old role kept a CA with the same name.
- directory_server_install role - limit anonymous access. The old role failed there, because its file had the wrong name.
- directory_server_install role - no longer set ``fs.file-max``, ``net.ipv4.ip_local_port_range`` and a limit of open files. The first lowered the default of Ubuntu, and the last had no effect on a service.
- directory_server_install role - restart the server only when something changed. The old role did it three times in every run.
- directory_server_replication_configure role - create an agreement for every partner, not only for the first.
- directory_server_replication_configure role - never send all data to a partner unless asked. The old role did it for every new agreement, so a server that was built again replaced the data of its partner with an empty directory.
- directory_server_replication_configure role - no longer pass the password on the command line.
- directory_server_replication_configure role - use the name ``supplier``, because ``master`` no longer works in Ubuntu 24.04.
- directory_server_uninstall role - keep the packages and folders when there are other instances.
- from_ldif, to_ldif filters - no longer put the data, which can hold passwords, in error messages.
- from_ldif, to_ldif filters - read and write binary values. The old filter failed on them.
- openssl_root_ca_install role - always create the revocation list, sign it with the password of the key, and give it the same issuer as the certificate. The old role only tried when it had found an expired certificate.
- openssl_root_ca_install role - fail when the password is wrong, the key is gone, or the variables do not match the certificate. The old role made a new key or certificate, which ends trust in everything the CA has signed.
- openssl_root_ca_install role - renew the revocation list only when it is about to expire.

New Plugins
-----------

Filter
~~~~~~

- lemchenet.identity.from_ldif - Turn LDIF into a list of directory entries
- lemchenet.identity.to_ldif - Turn a list of directory entries into LDIF
