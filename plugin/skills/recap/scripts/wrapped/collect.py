"""Read every transcript in parallel and merge the counts, with each row counted once."""
import multiprocessing
import os
import sys
import time

from .reader import session_of, transcripts
from .scan import merge, new_part, scan_file


def collect(home, year, quiet=False):
    """Count what Claude did in a year. Returns the merged counts and facts about the reading."""
    files = transcripts(home)
    total = new_part()
    seen = set()
    started = time.time()
    repeated = 0
    tasks = [(path, year, None) for path in files]
    with multiprocessing.Pool(min(len(files), os.cpu_count() or 1) or 1) as pool:
        for done, (path, part) in enumerate(zip(files, pool.imap(scan_file, tasks, chunksize=1)), 1):
            ids = part.pop("uuids")
            if not seen.isdisjoint(ids):
                # A fork or a resumed session copies rows of another transcript: read it again
                # without the rows already counted.
                before = len(ids)
                part = scan_file((path, year, seen))
                ids = part.pop("uuids")
                repeated += before - len(ids)
            seen.update(ids)
            merge(total, part)
            if not quiet and (done % 50 == 0 or done == len(files)):
                sys.stderr.write("\r  transcripts read: %d of %d" % (done, len(files)))
                sys.stderr.flush()
    if not quiet and files:
        sys.stderr.write("\n")
    read = {
        "files": len(files),
        "gigabytes": round(sum(os.path.getsize(p) for p in files if os.path.exists(p)) / 1e9, 1),
        "seconds": round(time.time() - started, 1),
        "rows_counted": len(seen),
        "rows_repeated": repeated,
        "sessions_on_disk": sorted({session_of(p) for p in files}),
    }
    return total, read
