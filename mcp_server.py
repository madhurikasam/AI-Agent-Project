
from pathlib import Path
import sys
from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv
load_dotenv()

from job_tracker import (
    list_jobs as _list_jobs,
    add_job as _add_job,
    update_status as _update_status
)

mcp = FastMCP("job-tools")

BASE_DIR = Path(__file__).resolve().parent
DOCS = BASE_DIR / "docs"


@mcp.tool()
def list_documents() -> list[str]:
    """List the user's documents (resume, job descriptions)."""
    return [p.name for p in DOCS.glob("*.txt")]


@mcp.tool()
def read_document(name: str) -> str:
    """Read the full text of one document."""
    path = DOCS / Path(name).name

    if not path.exists():
        return f"No document named {name}"

    return path.read_text(encoding="utf-8")


@mcp.tool()
def list_jobs(status: str = "all") -> list[dict]:
    """Show jobs in the tracker."""
    return _list_jobs(status)


@mcp.tool()
def add_job(
    title: str,
    company: str,
    status: str = "saved"
) -> dict:
    """Add a job to the tracker."""
    return _add_job(title, company, status)


@mcp.tool()
def update_status(company: str, status: str) -> dict:
    """Update the status of jobs at a company."""
    return _update_status(company, status)

@mcp.tool()
def count_jobs() -> dict:
    """Count how many jobs are in the tracker."""
    return {"total": len(_list_jobs("all"))}

if __name__ == "__main__":
    import sys
    print("Starting Job MCP Server...", file=sys.stderr)
    mcp.run(transport="stdio")
