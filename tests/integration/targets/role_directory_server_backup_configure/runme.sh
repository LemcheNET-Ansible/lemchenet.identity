#!/usr/bin/env bash
# A playbook of its own, because replication needs two servers in one play. They are two instances on
# the test host, which is in the inventory of the play twice.
set -eux
ansible-playbook -i "$INVENTORY_PATH" test.yml "$@"
