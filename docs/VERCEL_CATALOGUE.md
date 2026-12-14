# Vercel catalogue runtime

DevVault's API uses an immutable SQLite catalogue. Personal likes, history,
Watch Later items, notes and progress remain in browser localStorage; the API
does not write to the catalogue.

## Production storage

The Vercel deployment reads a private Blob archive containing:

- `devvault.db` — SQLite catalogue and FTS5 index.
- `taxonomy.json` — category and area definitions used by `/api/categories`.

The archive is deliberately not committed to Git. It is built from the local
database with SQLite's backup API, which captures a consistent snapshot even
when the local database uses a WAL file.

Create or refresh the archive from the repository root:

```bash
python scripts/package_vercel_catalogue.py
```

Upload it to the private `devvault-catalogue` Blob store:

```bash
vercel blob put data/devvault-catalogue.zip \
  --access private \
  --pathname catalogue/devvault-catalogue.zip \
  --content-type application/zip
```

Set these variables for the Vercel **Production** environment:

- `BLOB_READ_WRITE_TOKEN` — supplied by the private Blob store connection.
- `DEVVAULT_CATALOGUE_BLOB_URL` — the private URL returned by the upload.

Keep both values out of Git, client-side code, logs and public documentation.
The Blob store must be connected to the `dev-vault` project.

## Runtime behaviour

When `DEVVAULT_CATALOGUE_BLOB_URL` is present, the first database request in a
warm Vercel function instance downloads the archive to `/tmp`, extracts only
the two expected files, validates SQLite integrity and required tables, then
opens the database in read-only mode. The cached copy is reused for subsequent
requests handled by that instance. Each new instance may need its own download.

Without the Blob URL, local development continues to use
`data/devvault.db` and the external `hackertube-data/taxonomy.json` path.
The source database is never modified by the production API.

## Updating the catalogue

1. Refresh the local catalogue using the normal import workflow.
2. Run the packaging command above.
3. Upload to the same Blob pathname, using the CLI's overwrite option if it
   already exists.
4. The next cold function instance will fetch the refreshed archive. Existing
   warm instances keep their cached snapshot until they are recycled.

The optional embedding files are not part of this archive. Production search
therefore retains the lexical SQLite FTS5 fallback unless the embedding
artifacts are separately provisioned.
