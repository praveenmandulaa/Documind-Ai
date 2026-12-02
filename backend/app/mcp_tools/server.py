"""Private stdio server; owner is supplied by the authenticated host, never tool arguments."""
import os
from mcp.server.fastmcp import FastMCP
from app.ai.workflow import query, retrieve
from app.api.v1.analysis import analyze

mcp=FastMCP("DocuMind")
def owner(): return int(os.environ["DOCUMIND_MCP_OWNER"])
def owned(did):
    rows=query("SELECT id,name FROM documents WHERE owner=:u AND id=:d",u=owner(),d=did)
    if not rows: raise ValueError("Document not found")
    return rows[0]
@mcp.tool()
def list_documents() -> dict:
    """List up to 100 owned documents."""
    return {"documents":query("SELECT id,name FROM documents WHERE owner=:u ORDER BY id LIMIT 100",u=owner())}
@mcp.tool()
def count_documents() -> dict:
    """Count owned documents."""
    return {"count":query("SELECT count(*) AS n FROM documents WHERE owner=:u",u=owner())[0]["n"]}
@mcp.tool()
def get_document_metadata(document_id:int) -> dict:
    """Get metadata for an owned document."""
    return owned(document_id)
@mcp.tool()
def analyze_document(document_id:int) -> dict:
    """Get indexed document statistics."""
    owned(document_id)
    return analyze(document_id,owner()).model_dump()
@mcp.tool()
def get_document_chunks(document_id:int,limit:int=10) -> dict:
    """Get bounded indexed text from an owned document."""
    owned(document_id)
    return {"chunks":query("SELECT k.page,k.content FROM chunks k JOIN documents d ON d.id=k.document_id WHERE d.owner=:u AND d.id=:d ORDER BY k.id LIMIT :lim",u=owner(),d=document_id,lim=max(1,min(limit,20)))}
@mcp.tool()
def search_documents(question:str,document_id:int|None=None) -> dict:
    """Hybrid search across owned documents."""
    if not question.strip() or len(question)>4000: raise ValueError("Invalid question")
    if document_id is not None: owned(document_id)
    return retrieve(dict(uid=owner(),did=document_id,question=question,history=[],mode="rag",provider="ollama"))
@mcp.tool()
def compare_documents(question:str,first_id:int,second_id:int) -> dict:
    """Retrieve bounded evidence separately for two owned documents."""
    if first_id==second_id: raise ValueError("Select distinct documents")
    owned(first_id); owned(second_id)
    return {"first":search_documents(question,first_id),"second":search_documents(question,second_id)}
@mcp.tool()
def get_document_statistics() -> dict:
    """Count owned documents and indexed chunks."""
    return query("SELECT count(DISTINCT d.id) AS documents,count(k.id) AS chunks FROM documents d LEFT JOIN chunks k ON k.document_id=d.id WHERE d.owner=:u",u=owner())[0]
@mcp.tool()
def analyze_visual_page(document_id:int,page:int,question:str) -> dict:
    """Send an owned page to Gemini vision. Requires explicit cloud consent in the host."""
    if os.environ.get("DOCUMIND_VISUAL_CONSENT")!="1": raise ValueError("Cloud vision consent required")
    from app.services.vision import analyze_visual
    if len(question)>4000: raise ValueError("Question too long")
    return analyze_visual(owner(),document_id,page,question)
if __name__=="__main__": mcp.run(transport="stdio")
