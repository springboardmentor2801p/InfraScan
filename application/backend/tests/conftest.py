"""Give isolated backend tests a deterministic, non-production signing key."""
import os


_TEST_SECRET = "infrascan-isolated-test-signing-key-32-bytes-minimum"
_configured_secret = os.environ.get("JWT_SECRET_KEY")
if not _configured_secret or len(_configured_secret.encode("utf-8")) < 32:
    # This affects only the pytest process. Production configuration is never
    # rewritten, and a dedicated regression verifies weak keys are rejected.
    os.environ["JWT_SECRET_KEY"] = _TEST_SECRET
