"""Private child process used only by the guarded crash-recovery runner."""
import os
from pathlib import Path
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import uvicorn

import main

marker = os.environ.get("INFRASCAN_VALIDATION_CRASH_MARKER")
if marker:
    original_assess = main.assess_image_quality

    def pause_after_artifact_staging(image_path):
        # The prior analysis cache has already been staged by the endpoint.
        # Leave an intentionally incomplete replacement for recovery to clear.
        partial = main.ML_RESULTS_DIR / f"{Path(image_path).stem}_analysis.json"
        partial.write_text('{"partial":true}', encoding="utf-8")
        Path(marker).write_text("inference reached controlled interruption point", encoding="utf-8")
        time.sleep(120)
        return original_assess(image_path)

    main.assess_image_quality = pause_after_artifact_staging

post_commit_marker = os.environ.get("INFRASCAN_VALIDATION_POST_COMMIT_MARKER")
if post_commit_marker:
    from sqlalchemy.orm import Session

    original_commit = Session.commit

    def pause_after_analysis_commit(session, *args, **kwargs):
        changed_analysis = any(
            isinstance(row, main.UploadedImage)
            and session.is_modified(row, include_collections=False)
            for row in list(session.dirty)
        )
        result = original_commit(session, *args, **kwargs)
        if changed_analysis:
            Path(post_commit_marker).write_text("analysis DB transaction committed before artifact finalization", encoding="utf-8")
            time.sleep(120)
        return result

    Session.commit = pause_after_analysis_commit

port = int(sys.argv[1])
uvicorn.run(main.app, host="127.0.0.1", port=port, log_level="info")
