#!/bin/sh
set -e

echo "─── PDF Extractor Backend Starting ───"
echo "Waiting for database..."

# Wait for postgres
until python -c "import psycopg2; psycopg2.connect('$DATABASE_URL')" 2>/dev/null; do
  echo "  DB not ready, retrying in 2s..."
  sleep 2
done

echo "  ✓ Database connected"
exec "$@"
