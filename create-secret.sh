#!/usr/bin/env bash
# Creates the Kubernetes Secret with freshly generated passwords. Nothing is written to disk.
set -euo pipefail

root_password=$(openssl rand -hex 24)
db_password=$(openssl rand -hex 24)

kubectl create secret generic bookstore-secret --namespace bookstore \
  --from-literal=MONGO_INITDB_ROOT_USERNAME=admin \
  --from-literal=MONGO_INITDB_ROOT_PASSWORD="$root_password" \
  --from-literal=BOOKSTORE_DB_USER=bookstore_user \
  --from-literal=BOOKSTORE_DB_PASSWORD="$db_password" \
  --from-literal=MONGO_URI="mongodb://bookstore_user:${db_password}@mongodb:27017/BOOKSTORE"
