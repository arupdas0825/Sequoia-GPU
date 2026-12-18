# Local processing architecture

React calls the same-origin API on a loopback FastAPI process. SQLAlchemy manages a local SQLite file with foreign key enforcement. Photos, batch receipts, groups and jobs belong to one project. Project and photo IDs are never recycled. The browser receives metadata and lazy JPEG thumbnails. It requests a larger preview only for inspection.

## Import

Each multipart request contains files and a JSON form field named `info` with one UUID key and a list of relative paths. The UI sends up to ten files or approximately 64 MiB per request. A larger individual file travels alone. The application streams each spooled upload to a random local name inside the project's random directory. User paths are display metadata. A replay with the same project and key returns the saved batch receipt. A deliberate new import receives a new key.

A file must pass format checks, decode, SHA-256 hashing and preview generation before it is counted. Failure on an individual file produces a rejection entry. Database transaction failures trigger cleanup of the new batch files. An abrupt system crash can leave unindexed files inside the managed project folder. Deleting that project removes its entire managed folder.

## Processing

A single background worker handles analysis jobs, with cancellation checks between photos and comparison rounds. Each frame is analyzed at a maximum long edge of 1536 pixels. The CUDA bridge accepts packed 8-bit RGB input. It allocates one RGB buffer, one grayscale buffer, one float Laplacian buffer and a zero-initialized histogram, under 19 MiB of image buffers per frame. Driver and context memory are additional. A kernel failure switches processing to CPU. Memory telemetry comes from nvidia-smi when a device can be matched unambiguously.

Each job stores its actual checked, failed and CUDA file counts. Rebuilding groups is a separate stage. On restart an unfinished job becomes interrupted and can be run again. Group generation uses linear working memory with worst-case quadratic comparison time. Metadata for the project is returned as one response. The dashboard displays 24 cards per page.

## Deletion

Selections are validated against project ownership and Trash state before updates. The interface expands groups to a deduplicated list of individual IDs. Trash changes a database flag, preserving metadata and keep decisions. Groups are recalculated after trashing or restoring. Deleting a project requests cancellation, waits for the worker, records pending cleanup, removes the managed directory, then deletes the database row and its dependents. A filesystem error leaves the project available for a cleanup retry.
